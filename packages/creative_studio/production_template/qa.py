#!/usr/bin/env python3
"""QA a rendered episode: ffprobe, loudness, black frames, caption sync,
midpoint frames + contact sheet. Exit 1 on FAIL.

Usage: python3 qa.py episode.mp4 scene.json [--out-dir qa/]
"""
import argparse, json, os, re, shutil, subprocess, sys
try:  # Pillow optional: only the contact sheet needs it.
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = ImageDraw = ImageFont = None


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        class R:  # graceful missing-binary result, never a traceback
            returncode = 127
            stdout = ""
            stderr = f"{cmd[0]}: not found on PATH"
        return R()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4")
    ap.add_argument("scene")
    ap.add_argument("--out-dir")
    a = ap.parse_args()
    out_dir = a.out_dir or os.path.join(os.path.dirname(os.path.abspath(a.mp4)), "qa")
    os.makedirs(out_dir, exist_ok=True)
    if not shutil.which("ffprobe") or not shutil.which("ffmpeg"):
        print("FAIL tools: qa.py requires ffmpeg and ffprobe on PATH")
        sys.exit(1)
    cfg = json.load(open(a.scene, encoding="utf-8"))
    if "beats" in cfg:  # legacy pilot format
        scenes = cfg["beats"]
    else:
        scenes = cfg["scenes"]
    expected = sum(s["duration"] for s in scenes)
    checks = []

    def check(name, ok, detail):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")

    probe = run(["ffprobe", "-v", "error", "-show_format", "-show_streams",
                 "-of", "json", a.mp4])
    if probe.returncode != 0 or not probe.stdout.strip():
        check("ffprobe", False, probe.stderr.strip()[-300:] or "unreadable file")
        json.dump(checks, open(os.path.join(out_dir, "qa-report.json"), "w"), indent=1)
        sys.exit(1)
    info = json.loads(probe.stdout)
    streams = {s["codec_type"]: s for s in info["streams"]}
    dur = float(info["format"]["duration"])
    check("duration", abs(dur - expected) <= 0.6,
          f"{dur:.2f}s vs scenes {expected:.1f}s")
    v = streams.get("video", {})
    check("video", v.get("codec_name") == "h264",
          f"{v.get('codec_name')} {v.get('width')}x{v.get('height')} "
          f"r_frame_rate={v.get('r_frame_rate')}")
    au = streams.get("audio", {})
    check("audio_stream", au.get("codec_name") == "aac",
          f"{au.get('codec_name')} {au.get('sample_rate')}Hz ch={au.get('channels')}")

    vol = run(["ffmpeg", "-hide_banner", "-i", a.mp4, "-af", "volumedetect",
               "-f", "null", "-"]).stderr
    mean = re.search(r"mean_volume: (-?[\d.]+) dB", vol)
    peak = re.search(r"max_volume: (-?[\d.]+) dB", vol)
    mean_db = float(mean.group(1)) if mean else -99
    check("audio_not_silent", mean_db > -45,
          f"mean {mean_db} dB, max {peak.group(1) if peak else '?'} dB")
    loud = run(["ffmpeg", "-hide_banner", "-i", a.mp4, "-af",
                "loudnorm=print_format=summary", "-f", "null", "-"]).stderr
    lufs = re.search(r"Input Integrated:\s+(-?[\d.]+) LUFS", loud)
    print(f"INFO loudness: {lufs.group(1) if lufs else '?'} LUFS integrated "
          "(YouTube normalises to about -14; placeholder pad will read quiet)")

    black = run(["ffmpeg", "-hide_banner", "-i", a.mp4, "-vf",
                 "blackdetect=d=0.5:pix_th=0.05", "-f", "null", "-"]).stderr
    segs = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", black)
    long_black = [(float(s), float(e)) for s, e in segs if float(e) - float(s) > 1.0]
    check("no_long_black", not long_black, f"black segments>1s: {long_black}")

    srt = os.path.join(os.path.dirname(os.path.abspath(a.mp4)), "captions.srt")
    if os.path.exists(srt):
        blocks = [b for b in open(srt, encoding="utf-8").read().strip().split("\n\n") if b]
        check("captions_srt", len(blocks) == len(scenes),
              f"{len(blocks)} cues vs {len(scenes)} scenes")
    else:
        check("captions_srt", False, "captions.srt missing next to mp4")

    # midpoint frame per scene + contact sheet (look at it; numbers lie)
    starts, acc = [], 0.0
    for s in scenes:
        starts.append(acc)
        acc += s["duration"]
    thumbs = []
    for i, s in enumerate(scenes):
        mid = starts[i] + s["duration"] / 2
        frame = os.path.join(out_dir, f"frame-{i:02d}-{s['id']}.jpg")
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{mid:.2f}", "-i", a.mp4,
             "-frames:v", "1", "-q:v", "3", frame])
        if os.path.exists(frame):
            if Image is not None:
                im = Image.open(frame).convert("RGB")
                im.thumbnail((270, 480))
                thumbs.append((s["id"], mid, im))
            else:
                thumbs.append((s["id"], mid, None))
    check("frames_extracted", len(thumbs) == len(scenes),
          f"{len(thumbs)}/{len(scenes)} midpoint frames")
    if thumbs and Image is None:
        print("INFO contact sheet skipped: Pillow not installed (optional)")
    if thumbs and Image is not None:
        cols = 3
        rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 270, rows * 510), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        try:
            f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        except OSError:
            f = ImageFont.load_default()
        for i, (sid, mid, im) in enumerate(thumbs):
            x, y = (i % cols) * 270, (i // cols) * 510
            sheet.paste(im, (x, y + 30))
            d.text((x + 8, y + 5), f"{sid} @{mid:.1f}s", font=f, fill=(255, 255, 255))
        sheet_path = os.path.join(out_dir, "contact-sheet.jpg")
        sheet.save(sheet_path, quality=88)
        print(f"INFO contact sheet: {sheet_path} — open and eyeball every scene")

    report = {"mp4": os.path.abspath(a.mp4), "expected_s": expected,
              "duration_s": dur, "mean_volume_db": mean_db,
              "integrated_lufs": float(lufs.group(1)) if lufs else None,
              "checks": checks}
    with open(os.path.join(out_dir, "qa-report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    failed = [c for c in checks if not c["ok"]]
    print(f"QA {'FAIL' if failed else 'PASS'}: {len(checks) - len(failed)}/{len(checks)} checks")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
