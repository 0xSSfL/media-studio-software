"""Audio-stem timing derived from the actual audio, hash-keyed.

Fixes the stale-timing bug class: timing is never trusted from a cache
keyed by filename. Every stem is measured with ffprobe (duration) and
ffmpeg volumedetect (peak), and identified by sha256 of its bytes; a
replaced take with the same name produces a different key and therefore
new timing. Silent stems (peak <= -60 dB or no audio stream) are
reported as silent. Non-silence is not speech verification or release authorization.
"""
from __future__ import annotations

import hashlib
import json
import math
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
        vol = sp.run(["ffmpeg", "-nostdin", "-hide_banner", "-xerror", "-i", str(path),
                      "-map", "0:a:0", "-af", "volumedetect", "-f", "null", "-"],
                     text=True, capture_output=True)
        if vol.returncode:
            raise ValueError(f"audio decode failed for {path}: {vol.stderr[-500:]}")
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
    if (type(gap_seconds) not in (int, float) or not math.isfinite(gap_seconds)
            or gap_seconds < 0):
        raise ValueError("gap_seconds must be finite and nonnegative")
    gap_seconds = float(gap_seconds)
    entries, cursor = [], 0.0
    for item in stems:
        name, path = item if isinstance(item, (tuple, list)) else (Path(item).stem, item)
        if not isinstance(name, str) or not name.strip():
            raise ValueError("stem name must be a nonempty string")
        info = probe_stem(path)
        duration = info["duration_seconds"]
        if duration is None or not math.isfinite(duration) or duration <= 0:
            raise ValueError(f"no positive finite duration: {path}")
        if not math.isfinite(cursor + duration + gap_seconds):
            raise ValueError("audio timeline overflow")
        entries.append({"name": name, "start_seconds": round(cursor, 6),
                        "end_seconds": round(cursor + info["duration_seconds"], 6),
                        **info})
        cursor += info["duration_seconds"] + gap_seconds
    silent = [e["name"] for e in entries if e["silent"]]
    identity = {"schema": "houma-audio-timing/2", "gap_seconds": gap_seconds,
                "silence_peak_db": SILENCE_PEAK_DB,
                "stems": [{"name": e["name"], "sha256": e["sha256"],
                           "duration_seconds": e["duration_seconds"],
                           "sample_rate": e["sample_rate"]} for e in entries]}
    return {"schema": identity["schema"],
            "key": hashlib.sha256(json.dumps(identity, sort_keys=True,
                                            separators=(",", ":"), allow_nan=False).encode()).hexdigest(),
            "total_seconds": round(entries[-1]["end_seconds"], 6) if entries else 0.0,
            "silent_stems": silent,
            "all_stems_non_silent": bool(entries) and not silent,
            "publishable": False,
            "qualification": "Timing and peak detection only; speech, rights and owner publication approval not evaluated.",
            "entries": entries}
