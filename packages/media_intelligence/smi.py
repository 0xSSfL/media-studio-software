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
import argparse, hashlib, json, os, re, shutil, statistics, subprocess, sys, unicodedata
from datetime import datetime, timedelta, timezone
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

def run(cmd, timeout=1800):
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(
            cmd, 124, stdout="", stderr=f"timeout after {timeout}s: {cmd[0]}")
    except OSError as exc:
        return subprocess.CompletedProcess(
            cmd, 127, stdout="", stderr=f"cannot run {cmd[0]}: {exc}")

def _checked(cmd, what):
    """Fail visible: a failed ffmpeg/ffprobe pass must not read as
    'no cuts / no loudness / no silence' in the evidence envelope."""
    r = run(cmd)
    if r.returncode != 0:
        raise SystemExit(json.dumps(
            {"error": f"{what} failed exit {r.returncode}: "
                      f"{r.stderr.strip()[-300:]}"}))
    return r

def cmd_video(args):
    for b in (FFMPEG, FFPROBE):
        if shutil.which(b) is None:
            raise SystemExit(json.dumps({"error": f"required binary not found: {b} (set SMI_FFMPEG/SMI_FFPROBE)"}))
    src = Path(args.file)
    probe = json.loads(_checked([FFPROBE, "-v", "quiet", "-print_format", "json",
                            "-show_format", "-show_streams", str(src)],
                            "ffprobe").stdout)
    dur = float(probe["format"]["duration"])
    vs = next((s for s in probe["streams"] if s["codec_type"] == "video"), {})
    has_audio = any(s["codec_type"] == "audio" for s in probe["streams"])
    # scene cuts (method: chno analyze.py scene_times, threshold parameterised)
    r = _checked([FFMPEG, "-hide_banner", "-nostdin", "-i", str(src), "-vf",
             f"scale=320:180,select='gt(scene,{args.scene_threshold})',showinfo",
             "-f", "null", "-"], "scene detection")
    cuts = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]
    shots = [b - a for a, b in zip([0.0] + cuts, cuts + [dur])]
    # loudness (method: analyze.py loud()); no audio stream is a labelled
    # measurement gap (loudness/silence None), not a failed envelope.
    loud, sil = {}, []
    if has_audio:
        r = _checked([FFMPEG, "-hide_banner", "-nostdin", "-i", str(src), "-vn",
                 "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                 "loudness")
        m = re.search(r"\{\s*\"input_i\".*?\}", r.stderr, re.S)
        loud = json.loads(m.group(0)) if m else {}
        # silence fraction (method: analyze.py silence())
        r = _checked([FFMPEG, "-hide_banner", "-nostdin", "-i", str(src), "-vn",
                 "-af", "silencedetect=noise=-35dB:d=0.7", "-f", "null", "-"],
                 "silence detection")
        sil = [float(x) for x in re.findall(r"silence_duration: ([0-9.]+)", r.stderr)]
    r = _checked([FFMPEG, "-hide_banner", "-nostdin", "-i", str(src), "-vf",
             "scale=320:180,freezedetect=n=-60dB:d=2", "-f", "null", "-"],
             "freeze detection")
    frz = [float(x) for x in re.findall(r"freeze_duration: ([0-9.]+)", r.stderr)]
    data = {
        "duration_s": round(dur, 3), "width": vs.get("width"), "height": vs.get("height"),
        "scene_cuts_s": [round(c, 3) for c in cuts],
        "cuts_per_min": round(len(cuts) / dur * 60, 2) if dur else None,
        "median_shot_s": round(statistics.median(shots), 2) if shots else None,
        "loudness_lufs": float(loud["input_i"]) if "input_i" in loud else None,
        "true_peak_dbtp": float(loud["input_tp"]) if "input_tp" in loud else None,
        "has_audio": has_audio,
        "silence_s": round(sum(sil), 2) if has_audio else None,
        "freeze_s": round(sum(frz), 2),
        "freeze_fraction": round(sum(frz) / dur, 4) if dur else None,
    }
    return envelope("video-forensics", [src],
                    {"scene_threshold": args.scene_threshold}, "measured",
                    (["no audio stream: loudness/silence not measured"]
                     if not has_audio else []) +
                    ["scene score is a pixel-change proxy, not semantic shot detection",
                     "character/environment consistency is NOT measured here (LLM/vision layer)",
                     "freezedetect under-reports a freeze running to EOF (verified in test)"],
                    data)

def _is_youtube_sourced(raw, entries):
    """True when records are YouTube API-sourced: a source/platform field
    naming YouTube (top-level or per-entry) or a `yt:`-prefixed id.
    YouTube Developer Policies III.E.4.h: no derived metrics from API data
    unless the derived-metrics amendment has been accepted; non-authorized
    data retention is capped at 30 days."""
    def names_youtube(v):
        # Recurse dict/list values; match after stripping separators so
        # "You Tube", "you-tube", "youtube_data_api" all hit. Bare "yt" /
        # "youtu.be" platform values count too (fail closed).
        if isinstance(v, dict):
            return any(names_youtube(k) or names_youtube(x)
                       for k, x in v.items())
        if isinstance(v, (list, tuple)):
            return any(names_youtube(x) for x in v)
        if not isinstance(v, str):
            return False
        norm = re.sub(r"[\u200b-\u200d\ufeff]", "", unicodedata.normalize("NFKC", v)).strip().lower()
        squashed = re.sub(r"[^a-z0-9]", "", norm)
        return "youtube" in squashed or squashed in ("yt", "ytapi") \
            or re.match(r"(yt|youtube)\s*[:/]", norm) \
            or "youtu.be" in norm or "youtube.com" in norm
    def record_is_youtube(rec, depth=0):
        if depth > 8:
            return False
        if isinstance(rec, (list, tuple)):
            return any(record_is_youtube(x, depth + 1) for x in rec)
        if not isinstance(rec, dict):
            return False
        for k, v in rec.items():
            if not isinstance(k, str):
                continue
            key = re.sub(r"[\u200b-\u200d\ufeff]", "", unicodedata.normalize("NFKC", k)).strip().lower()
            if key in ("source", "platform") and names_youtube(v):
                return True
            if key == "id" and isinstance(v, str):
                vid = re.sub(r"[\u200b-\u200d\ufeff]", "", unicodedata.normalize("NFKC", v)).strip().lower()
                if re.match(r"(yt|youtube)\s*[:/]", vid) \
                        or "youtu.be/" in vid or "youtube.com/" in vid:
                    return True
            if isinstance(v, (dict, list, tuple)) and record_is_youtube(v, depth + 1):
                return True
        return False
    if record_is_youtube(raw):
        return True
    return any(record_is_youtube(e) for e in entries)

def _derived_amendment_accepted(config_path):
    """Read derived_metrics_amendment_accepted from a JSON config file
    (top-level or under a "youtube" section). Default False; a non-boolean
    value is an error, never truthy-coerced."""
    if not config_path:
        return False
    def no_dupes(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError(f"duplicate config key: {k}")
            obj[k] = v
        return obj
    try:
        cfg = json.loads(Path(config_path).read_text(),
                         object_pairs_hook=no_dupes)
    except (OSError, ValueError) as exc:
        raise SystemExit(json.dumps({"error": f"config unreadable: {exc}"}))
    if not isinstance(cfg, dict):
        raise SystemExit(json.dumps({"error": "config must be a JSON object"}))
    top = cfg.get("derived_metrics_amendment_accepted")
    if "youtube" in cfg and not isinstance(cfg["youtube"], dict):
        raise SystemExit(json.dumps(
            {"error": "youtube config section must be an object"}))
    nested = cfg["youtube"].get("derived_metrics_amendment_accepted") \
        if isinstance(cfg.get("youtube"), dict) else None
    for val in (top, nested):
        if val is not None and not isinstance(val, bool):
            raise SystemExit(json.dumps(
                {"error": "derived_metrics_amendment_accepted must be boolean"}))
    if top is not None and nested is not None and top != nested:
        raise SystemExit(json.dumps(
            {"error": "conflicting derived_metrics_amendment_accepted values"}))
    return bool(top if top is not None else nested)

def _parse_dt(value):
    if not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt

def _retention_expiry(raw, entry):
    """30-day non-authorized-data expiry, never trusted blindly: the
    earliest of (valid retention_expires_at, fetched_at/observed_at + 30d)
    across entry then raw; invalid/non-string values ignored; fallback
    now + 30d. Returns ISO string."""
    now = datetime.now(timezone.utc)
    cap = now + timedelta(days=30)  # unconditional: never retain >30d
    candidates = [cap]
    for src in (entry, raw if isinstance(raw, dict) else {}):
        if not isinstance(src, dict):
            continue
        exp = _parse_dt(src.get("retention_expires_at"))
        if exp:
            candidates.append(exp)
        for key in ("fetched_at", "observed_at"):
            base = _parse_dt(src.get(key))
            if base:
                try:
                    candidates.append(min(base, now) + timedelta(days=30))
                except OverflowError:
                    candidates.append(cap)
    try:
        return min(candidates).astimezone(timezone.utc).isoformat()
    except (OverflowError, ValueError):
        return cap.isoformat()

def _earliest_expiry(rows):
    parsed = [d for d in (_parse_dt(r.get("retention_expires_at"))
                           for r in rows) if d]
    return min(parsed).astimezone(timezone.utc).isoformat() if parsed else None

def cmd_catalogue(args):
    raw = json.loads(Path(args.file).read_text())
    entries = raw.get("entries", raw) if isinstance(raw, dict) else raw
    youtube = _is_youtube_sourced(raw, entries)
    amendment = _derived_amendment_accepted(getattr(args, "config", None))
    derived_allowed = (not youtube) or amendment
    rows = []
    for e in entries:
        if not isinstance(e, dict) or e.get("view_count") is None:
            continue
        row = {"id": e.get("id"), "title": e.get("title"),
               "views": e["view_count"], "duration_s": e.get("duration"),
               "upload_date": e.get("upload_date")}
        if youtube:
            row["retention_expires_at"] = _retention_expiry(raw, e)
        rows.append(row)
    params = {"reference": args.reference, "youtube_api_sourced": youtube,
              "derived_metrics_amendment_accepted": amendment}
    if not derived_allowed:
        # Raw passthrough only: no median/total/x_median/views_per_day and
        # no derived ordering. Delete or refresh by retention_expires_at.
        return envelope("channel-catalogue", [args.file], params,
                        "measured",
                        ["YouTube API-sourced records: derived metrics "
                         "disabled (Developer Policies III.E.4.h) until "
                         "derived_metrics_amendment_accepted is true in "
                         "--config; raw values only, input order preserved",
                         "non-authorized YouTube data: delete or refresh "
                         "by retention_expires_at (30-day cap)",
                         "metadata access does not authorize download or "
                         "republication"],
                        {"n": len(rows), "derived_metrics": "disabled",
                         "retention_expires_at": _earliest_expiry(rows),
                         "videos": rows})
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
    limitations = ["views/day = lifetime views / age, NOT current velocity",
                   "flat-playlist view counts may be rounded; subscriber count often absent"]
    data = {"n": len(rows), "median_views": med,
            "total_views": sum(views), "videos": rows}
    if youtube:
        limitations.append(
            "derived metrics are ours, not YouTube's (amendment accepted "
            "per config); titles/statistics still delete-or-refresh by "
            "retention_expires_at")
        data["derived_metrics"] = "ours-not-youtube"
        data["retention_expires_at"] = _earliest_expiry(rows)
    return envelope("channel-catalogue", [args.file], params,
                    "derived", limitations, data)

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
    c.add_argument("--config", help="JSON config; derived_metrics_amendment_accepted "
                   "(bool, default false) gates derived metrics on YouTube API-sourced records")
    c.set_defaults(fn=cmd_catalogue)
    m = sub.add_parser("comments"); m.add_argument("file"); m.set_defaults(fn=cmd_comments)
    args = ap.parse_args(argv)
    print(json.dumps(args.fn(args), ensure_ascii=False, indent=1))
    return 0

if __name__ == "__main__":
    sys.exit(main())
