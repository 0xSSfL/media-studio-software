#!/usr/bin/env python3
"""Source/output quality gate for clipping productions (ffprobe-verified).

Permanent lesson (JarlSpunk V2 quality correction, owner-approved corrected
excerpt 2026-12-24): acquire highest practical authorized native quality,
preserve native fps, verify effective motion cadence, avoid unnecessary
crop/upscale/re-encode, quality-based master (CRF18) and review (>=720p,
CRF20-22) exports. Nominal fps != smooth motion; upscaling/duplicated frames
restore no detail. This gate fails exports that destroy gaming quality.

Production entry point probes the ACTUAL media files with ffprobe; measured
fields (resolution/fps/duration/codec/bitrate) are never caller-supplied.
Only declared intent is accepted from the caller: --native-height (highest
authorized variant ceiling), --crop-width, --role, --expected-duration.
Acquiring below the native ceiling FAILS (the JarlSpunk root cause).

Usage:
  quality_gate.py --source SRC.mp4 --output OUT.mp4
      [--native-height N] [--crop-width N] [--role master|review]
      [--expected-duration SECONDS] [--json]
Exit 0 PASS, 1 FAIL (issues printed; measured facts included as provenance).

Limits: effective cadence (unique frames) and the encoder CRF value are not
directly ffprobe-measurable; they are covered only indirectly via fps and
bits/pixel/frame. Enforcement applies where this gate is invoked (the
packaging caller src/package_clip.py); there is no CI enforcement yet.
"""
import argparse
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

DELIVERY_CODECS = {"h264", "hevc", "av1", "vp9"}
MIN_BPPF = 0.04


def check(source, output, review=False):
    """Pure rule check on measured dicts (unit logic; see evaluate_files)."""
    issues = []
    native = source.get("native_height", source["height"])
    if source["height"] < native:
        issues.append(f"acquired {source['height']}p below native ceiling {native}p")
    if native >= 720 and output["height"] < 720:
        issues.append("output below 720p despite >=720p native source")
    if source["height"] >= 720 and output["height"] < 720:
        issues.append("output below 720p despite >=720p source")
    if output["fps"] < source["fps"] - 0.5:
        issues.append("fps reduced below native source")
    bppf = output["bitrate"] / (output["width"] * output["height"] * output["fps"])
    if bppf < MIN_BPPF:
        issues.append(f"bitrate too low: {bppf:.3f} bits/pixel/frame")
    if output["width"] > source.get("crop_width", source.get("width", output["width"])) * 1.5:
        issues.append("excessive upscale of cropped source")
    return issues


def _fps(stream):
    for key in ("avg_frame_rate", "r_frame_rate"):
        raw = stream.get(key)
        if raw:
            try:
                value = float(Fraction(raw))
            except (ValueError, ZeroDivisionError):
                continue
            if value > 0:
                return value
    return None


def probe_media(path, ffprobe="ffprobe"):
    """Measure a media file with ffprobe. Raises ValueError on any failure."""
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"media file not found: {path}")
    try:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-select_streams", "v:0",
             "-show_streams", "-show_format", "-of", "json", str(p)],
            capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f"ffprobe failed for {path}: {exc}") from exc
    if proc.returncode != 0:
        raise ValueError(f"ffprobe failed for {path}: {proc.stderr.strip()[:300]}")
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError(f"ffprobe returned unparseable output for {path}") from exc
    streams = data.get("streams") or []
    if not streams:
        raise ValueError(f"no video stream in {path}")
    stream, fmt = streams[0], data.get("format") or {}

    def _num(*values, cast=float):
        for v in values:
            if v is not None:
                try:
                    return cast(v)
                except (TypeError, ValueError):
                    continue
        return None

    bitrate = _num(stream.get("bit_rate"), cast=int)
    bitrate_source = "stream" if bitrate else None
    if not bitrate:
        bitrate = _num(fmt.get("bit_rate"), cast=int)
        bitrate_source = "format" if bitrate else None
    measured = {
        "path": str(p),
        "width": _num(stream.get("width"), cast=int),
        "height": _num(stream.get("height"), cast=int),
        "fps": _fps(stream),
        "codec": stream.get("codec_name"),
        "duration": _num(stream.get("duration"), fmt.get("duration")),
        "bitrate": bitrate,
        "bitrate_source": bitrate_source,
    }
    missing = [k for k in ("width", "height", "fps", "codec") if not measured[k]]
    if missing:
        raise ValueError(f"ffprobe could not measure {', '.join(missing)} in {path}")
    return measured


def evaluate_files(source_path, output_path, native_height=None, crop_width=None,
                   role="master", expected_duration=None, ffprobe="ffprobe"):
    """Probe both files and apply the gate. Returns a result dict."""
    intent = {"native_height": native_height, "crop_width": crop_width,
              "role": role, "expected_duration": expected_duration}
    result = {"pass": False, "issues": [], "intent": intent,
              "source": None, "output": None}
    probed = {}
    for label, path in (("source", source_path), ("output", output_path)):
        try:
            probed[label] = probe_media(path, ffprobe=ffprobe)
            result[label] = probed[label]
        except ValueError as exc:
            result["issues"].append(f"{label}: {exc}")
    if result["issues"]:
        return result
    src, out = probed["source"], probed["output"]
    if not out["bitrate"]:
        result["issues"].append("output bitrate not measurable; cannot verify quality")
        return result
    source = {"width": src["width"], "height": src["height"], "fps": src["fps"]}
    if native_height is not None:
        source["native_height"] = native_height
    if crop_width is not None:
        source["crop_width"] = crop_width
    output = {"width": out["width"], "height": out["height"],
              "fps": out["fps"], "bitrate": out["bitrate"]}
    issues = check(source, output, review=(role == "review"))
    if out["codec"] not in DELIVERY_CODECS:
        issues.append(f"output codec {out['codec']!r} not a delivery codec "
                      f"{sorted(DELIVERY_CODECS)}")
    if expected_duration is not None:
        if not out["duration"]:
            issues.append("output duration not measurable; cannot verify expected duration")
        else:
            tolerance = max(0.5, 0.02 * expected_duration)
            if abs(out["duration"] - expected_duration) > tolerance:
                issues.append(f"output duration {out['duration']:.2f}s deviates from "
                              f"expected {expected_duration:.2f}s by more than {tolerance:.2f}s")
    result["issues"] = issues
    result["pass"] = not issues
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", required=True, help="acquired source media file")
    parser.add_argument("--output", required=True, help="rendered output media file")
    parser.add_argument("--native-height", type=int, default=None,
                        help="declared intent: highest authorized native variant height")
    parser.add_argument("--crop-width", type=int, default=None,
                        help="declared intent: cropped source width before upscale")
    parser.add_argument("--role", choices=("master", "review"), default="master")
    parser.add_argument("--expected-duration", type=float, default=None,
                        help="declared intent: expected output duration in seconds")
    parser.add_argument("--ffprobe", default="ffprobe", help="ffprobe binary (default: PATH)")
    parser.add_argument("--json", action="store_true", help="emit result as JSON")
    args = parser.parse_args(argv)
    result = evaluate_files(args.source, args.output,
                            native_height=args.native_height,
                            crop_width=args.crop_width, role=args.role,
                            expected_duration=args.expected_duration,
                            ffprobe=args.ffprobe)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for label in ("source", "output"):
            m = result[label]
            if m:
                print(f"{label}: {m['width']}x{m['height']} {m['fps']:.3f}fps "
                      f"{m['codec']} duration={m['duration']} bitrate={m['bitrate']}")
        print("PASS" if result["pass"] else "FAIL")
        for issue in result["issues"]:
            print(f"- {issue}")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
