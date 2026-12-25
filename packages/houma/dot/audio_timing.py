"""Audio-stem timing derived from the actual audio, hash-keyed.

Fixes the stale-timing bug class: timing is never trusted from a cache
keyed by filename. Every stem is measured with ffprobe (duration) and
ffmpeg volumedetect (peak), and identified by sha256 of its bytes; a
replaced take with the same name produces a different key and therefore
new timing. Silent stems (peak <= -60 dB or no audio stream) are
reported as silent and make the whole timing never publishable.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess as sp
from pathlib import Path

SILENCE_PEAK_DB = -60.0


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def probe_stem(path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"audio stem missing: {path}")
    out = sp.run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                  "-of", "json", str(path)], text=True, capture_output=True)
    if out.returncode:
        raise ValueError(f"ffprobe failed for {path}: {out.stderr.strip()[:500]}")
    data = json.loads(out.stdout)
    audio = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    duration = None
    if audio and audio[0].get("duration") not in (None, "N/A"):
        duration = float(audio[0]["duration"])
    elif data.get("format", {}).get("duration") not in (None, "N/A"):
        duration = float(data["format"]["duration"])
    peak_db = None
    if audio:
        vol = sp.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(path),
                      "-map", "0:a:0", "-af", "volumedetect", "-f", "null", "-"],
                     text=True, capture_output=True)
        m = re.search(r"max_volume:\s*(-?[\d.]+|-inf) dB", vol.stderr)
        if m:
            peak_db = float("-inf") if m.group(1) == "-inf" else float(m.group(1))
    silent = (not audio) or peak_db is None or peak_db <= SILENCE_PEAK_DB
    return {"file": path.name, "sha256": sha256_file(path),
            "duration_seconds": duration,
            "sample_rate": int(audio[0]["sample_rate"]) if audio else None,
            "peak_db": (None if peak_db in (None, float("-inf")) else peak_db),
            "silent": silent}


def timing(stems, *, gap_seconds=0.0) -> dict:
    """Cumulative timing for ordered stems [(name, path), ...] or [path]."""
    entries, cursor = [], 0.0
    for item in stems:
        name, path = item if isinstance(item, (tuple, list)) else (Path(item).stem, item)
        info = probe_stem(path)
        if info["duration_seconds"] is None:
            raise ValueError(f"no measurable duration: {path}")
        entries.append({"name": name, "start_seconds": round(cursor, 6),
                        "end_seconds": round(cursor + info["duration_seconds"], 6),
                        **info})
        cursor += info["duration_seconds"] + gap_seconds
    silent = [e["name"] for e in entries if e["silent"]]
    return {"schema": "houma-audio-timing/1",
            "key": hashlib.sha256(
                "".join(e["sha256"] for e in entries).encode()).hexdigest(),
            "total_seconds": round(entries[-1]["end_seconds"], 6) if entries else 0.0,
            "silent_stems": silent,
            "publishable": bool(entries) and not silent,
            "entries": entries}
