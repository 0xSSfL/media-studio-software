#!/usr/bin/env python3
"""Source/output quality gate for clipping productions (ffprobe-verified).

Permanent lesson (JarlSpunk V2 quality correction, owner-approved corrected
excerpt 2026-12-24): acquire highest practical authorized native quality,
preserve native fps, verify effective motion cadence, avoid unnecessary
crop/upscale/re-encode, quality-based master (CRF18) and review (>=720p,
CRF20-22) exports. Nominal fps != smooth motion; upscaling/duplicated frames
restore no detail. This gate fails exports that destroy gaming quality.

Production entry point probes the ACTUAL media files with ffprobe; measured
fields (resolution/fps/duration/codec/bitrate/audio) are never
caller-supplied. Only declared intent is accepted from the caller:
--native-height (highest authorized variant ceiling), --crop-width, --role,
--expected-duration, and the explicit exceptions --allow-silent /
--allow-fps-increase / --allow-reframe (recorded in the result intent).
Acquiring below the native ceiling FAILS (the JarlSpunk root cause).

Role policy (2026-12-25 independent-review fix; previously master and
review were indistinguishable and a 1080p30 -> 720p60 "master" passed):
  master  output height must preserve source height (2% tolerance for
          mod-16 cropping); downscaling is a review export, not a master.
  review  output height must be >= 720p when the native/source is >= 720p.
  both    fps must neither drop below nor inflate above the source fps
          (0.5 fps tolerance; fake-doubled 30 -> 60 fails), aspect ratio
          must not change unless a crop/reframe is declared, and upscale
          beyond 1.5x in either dimension fails.

Audio policy (same fix; previously the probe selected only v:0, so a
voiced source could lose its voice and still pass): the output is fully
decoded with ffmpeg and its loudness/true peak measured with loudnorm.
Missing audio, a silent output that was not declared with --allow-silent,
audio/video duration or start-offset mismatch, integrated loudness
outside --target-lufs +/- --loudness-tolerance (default -16 +/- 1 LUFS,
the existing clipmint_components.validate_loudness policy), or true peak
above --true-peak-max (default -1.5 dBTP) all FAIL. Unmeasurable audio
fails closed, never passes unverified.

Usage:
  quality_gate.py --source SRC.mp4 --output OUT.mp4
      [--native-height N] [--crop-width N] [--role master|review]
      [--expected-duration SECONDS] [--allow-silent]
      [--allow-fps-increase] [--allow-reframe] [--json]
Exit 0 PASS, 1 FAIL (issues printed; measured facts included as provenance).

Limits: effective cadence (unique frames) and the encoder CRF value are not
directly ffprobe-measurable; they are covered only indirectly via fps and
bits/pixel/frame. The source file is probed but not fully decoded (only
the delivered output is); caption bounds, rights and editorial quality are
separate gates. Enforcement applies where this gate is invoked (the
packaging caller src/package_clip.py); there is no CI enforcement yet.
"""
import argparse
import json
import math
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clipmint_components import parse_loudness_output, validate_loudness

DELIVERY_CODECS = {"h264", "hevc", "av1", "vp9"}
MIN_BPPF = 0.04
FPS_TOLERANCE = 0.5
MASTER_HEIGHT_TOLERANCE = 0.02   # mod-16 crop slack, not a downscale
ASPECT_TOLERANCE = 0.02
MAX_UPSCALE = 1.5
TARGET_LUFS = -16.0
LOUDNESS_TOLERANCE = 1.0
TRUE_PEAK_MAX = -1.5
DECODE_ERROR_MARKERS = ("error while decoding", "invalid data",
                        "concealing errors", "corrupt input",
                        "conversion failed")


def check(source, output, review=False, allow_silent=False,
          allow_fps_increase=False, allow_reframe=False):
    """Pure rule check on measured dicts (unit logic; see evaluate_files).

    Audio presence is enforced only when the dicts carry "has_audio"
    (evaluate_files always supplies it from ffprobe); legacy dicts without
    the key are treated as unknown here, never as verified-silent.
    """
    issues = []
    native = source.get("native_height", source["height"])
    if source["height"] < native:
        issues.append(f"acquired {source['height']}p below native ceiling {native}p")
    if max(native, source["height"]) >= 720 and output["height"] < 720:
        issues.append("output below 720p despite >=720p native/source")
    if not review and output["height"] < source["height"] * (1 - MASTER_HEIGHT_TOLERANCE):
        issues.append(
            f"master output {output['height']}p downscaled below source "
            f"{source['height']}p (downscale is a review export, not a master)")
    if output["fps"] < source["fps"] - FPS_TOLERANCE:
        issues.append("fps reduced below native source")
    if output["fps"] > source["fps"] + FPS_TOLERANCE and not allow_fps_increase:
        issues.append(
            f"fps inflated above native source ({source['fps']:g} -> "
            f"{output['fps']:g}); duplicated/interpolated frames restore no "
            "detail (declare --allow-fps-increase if intentional)")
    bitrate = output.get("bitrate")
    if not bitrate or not output.get("width") or not output.get("fps"):
        issues.append("output bitrate/resolution/fps not measurable; "
                      "cannot verify quality")
    else:
        bppf = bitrate / (output["width"] * output["height"] * output["fps"])
        if bppf < MIN_BPPF:
            issues.append(f"bitrate too low: {bppf:.3f} bits/pixel/frame")
    crop_width = source.get("crop_width", source.get("width", output["width"]))
    if output["width"] > crop_width * MAX_UPSCALE:
        issues.append("excessive upscale of cropped source (width)")
    if output["height"] > source["height"] * MAX_UPSCALE:
        issues.append("excessive upscale of source (height)")
    if (source.get("width") and source.get("height")
            and output.get("width") and output.get("height")
            and "crop_width" not in source and not allow_reframe):
        src_ar = source["width"] / source["height"]
        out_ar = output["width"] / output["height"]
        if abs(out_ar - src_ar) / src_ar > ASPECT_TOLERANCE:
            issues.append(
                f"aspect ratio changed {src_ar:.3f} -> {out_ar:.3f} with no "
                "declared crop/reframe (possible stretch; declare "
                "--crop-width or --allow-reframe if intentional)")
    if source.get("has_audio") and not output.get("has_audio") \
            and not allow_silent:
        issues.append("output has no audio stream but source has audio "
                      "(declare --allow-silent if intentional)")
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
    """Measure a media file with ffprobe. Raises ValueError on any failure.

    All streams are probed (not just v:0): the result carries the video
    facts plus has_audio and the first audio stream's codec/sample
    rate/channels/duration/start_time, so audio loss is measurable.
    """
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"media file not found: {path}")
    try:
        proc = subprocess.run(
            [ffprobe, "-v", "error",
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
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video is None:
        raise ValueError(f"no video stream in {path}")
    audios = [s for s in streams if s.get("codec_type") == "audio"]
    fmt = data.get("format") or {}

    def _num(*values, cast=float):
        for v in values:
            if v is not None:
                try:
                    return cast(v)
                except (TypeError, ValueError):
                    continue
        return None

    bitrate = _num(video.get("bit_rate"), cast=int)
    bitrate_source = "stream" if bitrate else None
    if not bitrate:
        bitrate = _num(fmt.get("bit_rate"), cast=int)
        bitrate_source = "format" if bitrate else None
    audio = None
    if audios:
        a = audios[0]
        audio = {
            "codec": a.get("codec_name"),
            "sample_rate": _num(a.get("sample_rate"), cast=int),
            "channels": _num(a.get("channels"), cast=int),
            "duration": _num(a.get("duration")),
            "start_time": _num(a.get("start_time")),
            "bitrate": _num(a.get("bit_rate"), cast=int),
        }
    measured = {
        "path": str(p),
        "width": _num(video.get("width"), cast=int),
        "height": _num(video.get("height"), cast=int),
        "fps": _fps(video),
        "codec": video.get("codec_name"),
        "duration": _num(video.get("duration"), fmt.get("duration")),
        "start_time": _num(video.get("start_time")),
        "bitrate": bitrate,
        "bitrate_source": bitrate_source,
        "has_audio": bool(audios),
        "audio_stream_count": len(audios),
        "audio": audio,
    }
    missing = [k for k in ("width", "height", "fps", "codec") if not measured[k]]
    if missing:
        raise ValueError(f"ffprobe could not measure {', '.join(missing)} in {path}")
    return measured


def decode_and_measure_audio(path, has_audio=True, ffmpeg="ffmpeg",
                             timeout=1800):
    """Fully decode the output once; measure loudness/true peak if audio.

    Returns {"decode_ok": bool, "decode_errors": [...],
             "integrated_lufs": float|None, "true_peak_db": float|None,
             "error": str|None}. Failures are reported, never hidden:
    a missing/timing-out ffmpeg yields decode_ok=False with the reason.
    """
    cmd = [ffmpeg, "-hide_banner", "-v", "info", "-i", str(path)]
    if has_audio:
        cmd += ["-af", "loudnorm=print_format=json"]
    cmd += ["-f", "null", "-"]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"decode_ok": False, "decode_errors": [],
                "integrated_lufs": None, "true_peak_db": None,
                "loudness_note": None, "error": f"ffmpeg decode failed to run: {exc}"}
    errors = [ln.strip()[:200] for ln in proc.stderr.splitlines()
              if any(m in ln.lower() for m in DECODE_ERROR_MARKERS)]
    measured = parse_loudness_output(proc.stderr) if has_audio else None
    lufs = measured["integrated_lufs"] if measured else None
    peak = measured["true_peak_db"] if measured else None
    note = None
    if lufs is not None and not math.isfinite(lufs):
        note = "integrated loudness is -inf (silent audio track)"
        lufs = None
    if peak is not None and not math.isfinite(peak):
        peak = None
    return {
        "decode_ok": proc.returncode == 0 and not errors,
        "decode_errors": errors[:20],
        "integrated_lufs": lufs,
        "true_peak_db": peak,
        "loudness_note": note,
        "error": None if proc.returncode == 0 else
                 f"ffmpeg decode exited {proc.returncode}: "
                 f"{proc.stderr.strip()[-300:]}",
    }


def evaluate_files(source_path, output_path, native_height=None, crop_width=None,
                   role="master", expected_duration=None, ffprobe="ffprobe",
                   ffmpeg="ffmpeg", allow_silent=False,
                   allow_fps_increase=False, allow_reframe=False,
                   target_lufs=TARGET_LUFS,
                   loudness_tolerance=LOUDNESS_TOLERANCE,
                   true_peak_max=TRUE_PEAK_MAX, decode_timeout=1800):
    """Probe both files, decode/measure the output, apply the gate."""
    intent = {"native_height": native_height, "crop_width": crop_width,
              "role": role, "expected_duration": expected_duration,
              "allow_silent": allow_silent,
              "allow_fps_increase": allow_fps_increase,
              "allow_reframe": allow_reframe,
              "target_lufs": target_lufs,
              "loudness_tolerance": loudness_tolerance,
              "true_peak_max": true_peak_max}
    result = {"pass": False, "issues": [], "intent": intent,
              "source": None, "output": None,
              "audio_measurement": None, "decode_ok": None}
    if role not in ("master", "review"):
        result["issues"].append(f"unknown role {role!r} (master|review)")
        return result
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
    source = {"width": src["width"], "height": src["height"], "fps": src["fps"],
              "has_audio": src["has_audio"]}
    if native_height is not None:
        source["native_height"] = native_height
    if crop_width is not None:
        source["crop_width"] = crop_width
    output = {"width": out["width"], "height": out["height"],
              "fps": out["fps"], "bitrate": out["bitrate"],
              "has_audio": out["has_audio"]}
    issues = check(source, output, review=(role == "review"),
                   allow_silent=allow_silent,
                   allow_fps_increase=allow_fps_increase,
                   allow_reframe=allow_reframe)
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
    # Audio bounds: a present-but-truncated/offset track is a sync defect.
    if out["audio"]:
        a_dur, v_dur = out["audio"]["duration"], out["duration"]
        if a_dur and v_dur and abs(a_dur - v_dur) > max(0.5, 0.02 * v_dur):
            issues.append(f"audio duration {a_dur:.2f}s mismatches video "
                          f"duration {v_dur:.2f}s")
        a_start, v_start = out["audio"]["start_time"], out["start_time"]
        if a_start is not None and v_start is not None \
                and abs(a_start - v_start) > 0.5:
            issues.append(f"audio start {a_start:.2f}s offset from video "
                          f"start {v_start:.2f}s by more than 0.5s")
    elif not allow_silent and not src["has_audio"]:
        issues.append("output has no audio stream and silent output was "
                      "not declared (--allow-silent)")
    # Full decode + loudness/true-peak measurement of the delivered file.
    measurement = decode_and_measure_audio(
        output_path, has_audio=out["has_audio"], ffmpeg=ffmpeg,
        timeout=decode_timeout)
    result["audio_measurement"] = measurement
    result["decode_ok"] = measurement["decode_ok"]
    if not measurement["decode_ok"]:
        detail = measurement["error"] or "; ".join(measurement["decode_errors"][:3])
        issues.append(f"output failed full decode verification: {detail}")
    if out["has_audio"] and not allow_silent:
        verdict = validate_loudness(
            {"integrated_lufs": measurement["integrated_lufs"],
             "true_peak_db": measurement["true_peak_db"]},
            target_lufs=target_lufs, tolerance=loudness_tolerance,
            true_peak_max=true_peak_max)
        if not verdict["pass"]:
            note = measurement.get("loudness_note")
            issues.append(f"audio loudness/true-peak FAIL: {verdict['reason']} "
                          f"(measured {measurement['integrated_lufs']} LUFS, "
                          f"{measurement['true_peak_db']} dBTP"
                          + (f"; {note})" if note else ")"))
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
    parser.add_argument("--allow-silent", action="store_true",
                        help="declared intent: output is intentionally silent")
    parser.add_argument("--allow-fps-increase", action="store_true",
                        help="declared intent: fps above source is intentional")
    parser.add_argument("--allow-reframe", action="store_true",
                        help="declared intent: aspect-ratio change is a reframe")
    parser.add_argument("--target-lufs", type=float, default=TARGET_LUFS)
    parser.add_argument("--loudness-tolerance", type=float,
                        default=LOUDNESS_TOLERANCE)
    parser.add_argument("--true-peak-max", type=float, default=TRUE_PEAK_MAX)
    parser.add_argument("--ffmpeg", default="ffmpeg",
                        help="ffmpeg binary for decode/loudness (default: PATH)")
    parser.add_argument("--ffprobe", default="ffprobe", help="ffprobe binary (default: PATH)")
    parser.add_argument("--json", action="store_true", help="emit result as JSON")
    args = parser.parse_args(argv)
    result = evaluate_files(args.source, args.output,
                            native_height=args.native_height,
                            crop_width=args.crop_width, role=args.role,
                            expected_duration=args.expected_duration,
                            ffprobe=args.ffprobe, ffmpeg=args.ffmpeg,
                            allow_silent=args.allow_silent,
                            allow_fps_increase=args.allow_fps_increase,
                            allow_reframe=args.allow_reframe,
                            target_lufs=args.target_lufs,
                            loudness_tolerance=args.loudness_tolerance,
                            true_peak_max=args.true_peak_max)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for label in ("source", "output"):
            m = result[label]
            if m:
                audio = (f" audio={m['audio']['codec']} "
                         f"{m['audio']['sample_rate']}Hz" if m["audio"]
                         else " audio=none")
                print(f"{label}: {m['width']}x{m['height']} {m['fps']:.3f}fps "
                      f"{m['codec']} duration={m['duration']} "
                      f"bitrate={m['bitrate']}{audio}")
        meas = result["audio_measurement"]
        if meas:
            print(f"decode_ok={result['decode_ok']} "
                  f"loudness={meas['integrated_lufs']} LUFS "
                  f"true_peak={meas['true_peak_db']} dBTP")
        print("PASS" if result["pass"] else "FAIL")
        for issue in result["issues"]:
            print(f"- {issue}")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
