#!/usr/bin/env python3
"""smi — Shared Media Intelligence glue (stdlib only).

Smallest missing piece identified in divisions/04-shared-media-intelligence.md:
one deterministic CLI + evidence envelope over methods that already exist
scattered per-investigation scripts (ffmpeg scene/loudnorm/silence/freeze
forensics; catalogue median/outlier math; yt-dlp comment pulls).
No network, no installs, no LLM: interpretation is explicitly out of scope and
returned as null for a separate prompt/workflow layer.

Every command prints one JSON envelope:
  {schema, capability, deterministic, provenance{tool,inputs[{path,sha256}],
   observed_at, parameters}, confidence, limitations[], data, interpretation}
"""
import argparse, hashlib, json, os, re, shutil, statistics, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "smi/1"
FFMPEG = os.environ.get("SMI_FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("SMI_FFPROBE", "ffprobe")

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def envelope(capability, inputs, parameters, confidence, limitations, data):
    return {
        "schema": SCHEMA,
        "capability": capability,
        "deterministic": True,
        "provenance": {
            "tool": "smi.py (ffmpeg/ffprobe subprocess; stdlib)",
            "inputs": [{"path": str(p), "sha256": sha256(p)} for p in inputs],
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "parameters": parameters,
        },
        "confidence": confidence,  # measured | derived | sample-limited
        "limitations": limitations,
        "data": data,
        "rights": {"status": "unknown-no-use"},
        "interpretation": None,  # LLM/agent layer fills this, never this tool
    }

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def cmd_video(args):
    for b in (FFMPEG, FFPROBE):
        if shutil.which(b) is None:
            raise SystemExit(json.dumps({"error": f"required binary not found: {b} (set SMI_FFMPEG/SMI_FFPROBE)"}))
    src = Path(args.file)
    probe = json.loads(run([FFPROBE, "-v", "quiet", "-print_format", "json",
                            "-show_format", "-show_streams", str(src)]).stdout)
    dur = float(probe["format"]["duration"])
    vs = next((s for s in probe["streams"] if s["codec_type"] == "video"), {})
    # scene cuts (method: chno analyze.py scene_times, threshold parameterised)
    r = run([FFMPEG, "-hide_banner", "-nostdin", "-i", str(src), "-vf",
             f"scale=320:180,select='gt(scene,{args.scene_threshold})',showinfo",
             "-f", "null", "-"])
    cuts = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]
    shots = [b - a for a, b in zip([0.0] + cuts, cuts + [dur])]
    # loudness (method: analyze.py loud())
    r = run([FFMPEG, "-hide_banner", "-nostdin", "-i", str(src), "-vn",
             "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    m = re.search(r"\{\s*\"input_i\".*?\}", r.stderr, re.S)
    loud = json.loads(m.group(0)) if m else {}
    # silence + freeze fractions (method: analyze.py silence()/freeze())
    r = run([FFMPEG, "-hide_banner", "-nostdin", "-i", str(src), "-vn",
             "-af", "silencedetect=noise=-35dB:d=0.7", "-f", "null", "-"])
    sil = [float(x) for x in re.findall(r"silence_duration: ([0-9.]+)", r.stderr)]
    r = run([FFMPEG, "-hide_banner", "-nostdin", "-i", str(src), "-vf",
             "scale=320:180,freezedetect=n=-60dB:d=2", "-f", "null", "-"])
    frz = [float(x) for x in re.findall(r"freeze_duration: ([0-9.]+)", r.stderr)]
    data = {
        "duration_s": round(dur, 3), "width": vs.get("width"), "height": vs.get("height"),
        "scene_cuts_s": [round(c, 3) for c in cuts],
        "cuts_per_min": round(len(cuts) / dur * 60, 2) if dur else None,
        "median_shot_s": round(statistics.median(shots), 2) if shots else None,
        "loudness_lufs": float(loud["input_i"]) if "input_i" in loud else None,
        "true_peak_dbtp": float(loud["input_tp"]) if "input_tp" in loud else None,
        "silence_s": round(sum(sil), 2), "freeze_s": round(sum(frz), 2),
        "freeze_fraction": round(sum(frz) / dur, 4) if dur else None,
    }
    return envelope("video-forensics", [src],
                    {"scene_threshold": args.scene_threshold}, "measured",
                    ["scene score is a pixel-change proxy, not semantic shot detection",
                     "character/environment consistency is NOT measured here (LLM/vision layer)",
                     "freezedetect under-reports a freeze running to EOF (verified in test)"],
                    data)

def cmd_catalogue(args):
    raw = json.loads(Path(args.file).read_text())
    entries = raw.get("entries", raw) if isinstance(raw, dict) else raw
    rows = []
    for e in entries:
        if not isinstance(e, dict) or e.get("view_count") is None:
            continue
        rows.append({"id": e.get("id"), "title": e.get("title"),
                     "views": e["view_count"], "duration_s": e.get("duration"),
                     "upload_date": e.get("upload_date")})
    views = [r["views"] for r in rows]
    med = statistics.median(views) if views else None
    ref = datetime.fromisoformat(args.reference).replace(tzinfo=timezone.utc) if args.reference else None
    for r in rows:
        r["x_median"] = round(r["views"] / med, 2) if med else None
        r["views_per_day"] = None
        if ref and r["upload_date"]:
            up = datetime.strptime(r["upload_date"], "%Y%m%d").replace(tzinfo=timezone.utc)
            age = max((ref - up).total_seconds() / 86400, 0.04)
            r["views_per_day"] = round(r["views"] / age, 1)
    rows.sort(key=lambda r: -r["views"])
    return envelope("channel-catalogue", [args.file], {"reference": args.reference},
                    "derived",
                    ["views/day = lifetime views / age, NOT current velocity",
                     "flat-playlist view counts may be rounded; subscriber count often absent"],
                    {"n": len(rows), "median_views": med,
                     "total_views": sum(views), "videos": rows})

def cmd_comments(args):
    raw = json.loads(Path(args.file).read_text())
    comments = raw.get("comments") or []
    parents = [c for c in comments if not c.get("parent") or c.get("parent") == "root"]
    return envelope("comments", [args.file], {}, "sample-limited",
                    ["commenters are a self-selected sliver, not the audience",
                     "reply threads may be absent (403 observed 2026-12-24); counts include replies upstream"],
                    {"pulled": len(comments), "parents": len(parents),
                     "declared_comment_count": raw.get("comment_count"),
                     "coverage": (round(len(comments) / raw["comment_count"], 4)
                                  if raw.get("comment_count") else None)})

def main(argv=None):
    ap = argparse.ArgumentParser(prog="smi")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("video"); v.add_argument("file")
    v.add_argument("--scene-threshold", type=float, default=0.35); v.set_defaults(fn=cmd_video)
    c = sub.add_parser("catalogue"); c.add_argument("file")
    c.add_argument("--reference", help="ISO instant for views/day, e.g. 2026-12-24T08:00:00")
    c.set_defaults(fn=cmd_catalogue)
    m = sub.add_parser("comments"); m.add_argument("file"); m.set_defaults(fn=cmd_comments)
    args = ap.parse_args(argv)
    print(json.dumps(args.fn(args), ensure_ascii=False, indent=1))
    return 0

if __name__ == "__main__":
    sys.exit(main())
