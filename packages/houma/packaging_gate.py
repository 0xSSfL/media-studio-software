#!/usr/bin/env python3
"""Packaging gate for original (Houma) animation masters.

Modelled on packages/clipping/src/package_clip.py (ffprobe-verified,
FAIL = nothing packaged) and the handoff verify_delivery checks
(native raster, exact decoded frame count, silent 48 kHz slots).
Measured fields come from ffprobe only; the caller declares intent
(format H/V, fps, expected frames/duration, audio expectation).
This gate proves technical delivery shape only -- never artistic
quality, voice rights or publishability.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path

DELIVERY_CODECS = {"h264", "hevc", "av1", "vp9"}
NATIVE = {"H": (1920, 1080), "V": (1080, 1920)}


def _fps(stream):
    for key in ("avg_frame_rate", "r_frame_rate"):
        try:
            value = float(Fraction(stream.get(key) or ""))
        except (ValueError, ZeroDivisionError):
            continue
        if value > 0:
            return value
    return None


def probe(path, ffprobe="ffprobe"):
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"media file not found: {path}")
    proc = subprocess.run(
        [ffprobe, "-v", "error", "-count_frames", "-show_streams",
         "-show_format", "-of", "json", str(p)],
        capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        raise ValueError(f"ffprobe failed for {path}: {proc.stderr.strip()}")
    data = json.loads(proc.stdout)
    streams = data.get("streams") or []
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if video is None:
        raise ValueError(f"no video stream in {path}")
    frames = video.get("nb_read_frames") or video.get("nb_frames")
    return {
        "path": str(p), "codec": video.get("codec_name"),
        "width": video.get("width"), "height": video.get("height"),
        "fps": _fps(video),
        "frames": int(frames) if str(frames).isdigit() else None,
        "duration_seconds": float((data.get("format") or {}).get("duration") or 0) or None,
        "has_audio": audio is not None,
        "audio_codec": (audio or {}).get("codec_name"),
        "audio_sample_rate": int(audio["sample_rate"]) if audio and str(audio.get("sample_rate")).isdigit() else None,
        "bytes": p.stat().st_size,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
    }


def check(measured, fmt=None, fps=None, expected_frames=None,
          expected_duration=None, audio="any"):
    """Pure rule check on a measured dict. audio: any|required|silent-slot
    (silent-slot = audio stream present at 48 kHz; silence itself is not
    measured here -- that stays a QA/ear judgement)."""
    issues = []
    if measured.get("codec") not in DELIVERY_CODECS:
        issues.append(f"non-delivery codec {measured.get('codec')!r}")
    if fmt is not None:
        if fmt not in NATIVE:
            issues.append(f"unknown format {fmt!r} (H or V)")
        elif (measured.get("width"), measured.get("height")) != NATIVE[fmt]:
            issues.append(
                f"raster {measured.get('width')}x{measured.get('height')}"
                f" != native {fmt} {NATIVE[fmt][0]}x{NATIVE[fmt][1]}")
    if fps is not None and (measured.get("fps") is None
                            or abs(measured["fps"] - fps) > 0.01):
        issues.append(f"fps {measured.get('fps')} != declared {fps}")
    if expected_frames is not None and measured.get("frames") != expected_frames:
        issues.append(
            f"decoded frames {measured.get('frames')} != expected {expected_frames}")
    if expected_duration is not None:
        dur = measured.get("duration_seconds")
        if dur is None or abs(dur - expected_duration) > 0.5:
            issues.append(f"duration {dur} != expected {expected_duration}s")
    if audio == "required" and not measured.get("has_audio"):
        issues.append("audio required but no audio stream")
    if audio == "silent-slot":
        if not measured.get("has_audio"):
            issues.append("silent-slot expects a present (silent) audio stream")
        elif measured.get("audio_sample_rate") != 48000:
            issues.append(
                f"silent slot sample rate {measured.get('audio_sample_rate')} != 48000")
    return issues


def evaluate(path, **intent):
    measured = probe(path)
    issues = check(measured, **intent)
    return {"ok": not issues, "issues": issues, "measured": measured,
            "intent": {k: v for k, v in intent.items() if v is not None},
            "limitations": ["technical shape only; no artistic/voice/"
                            "rights/publish judgement"]}


def package(path, out_dir, **intent):
    """Copy master + write evidence JSON only on gate PASS (atomic)."""
    result = evaluate(path, **intent)
    if not result["ok"]:
        return result
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    dest = out / Path(path).name
    tmp = dest.with_suffix(dest.suffix + ".part")
    shutil.copyfile(path, tmp)
    os.replace(tmp, dest)
    evidence = out / "packaging-gate.json"
    etmp = evidence.with_suffix(".json.part")
    etmp.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    os.replace(etmp, evidence)
    result["packaged_to"] = str(dest)
    result["evidence"] = str(evidence)
    return result
