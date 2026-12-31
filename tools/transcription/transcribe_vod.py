#!/usr/bin/env python3
"""Transcribe a full live/VOD (the clipping pipeline's mandatory first step).

Why this exists: the 2026-12-31 Vodka 8h VOD was transcribed by ad-hoc
one-off scripts (faster-whisper `small`, language=ar, chunked by hand,
merged by hand). This is that workflow as a reusable, resumable tool.

Pipeline: ffmpeg extracts 16 kHz mono WAV chunks -> faster-whisper per
chunk (parallel workers) -> merge into one timestamped transcript with
absolute VOD timestamps `[H:MM:SS] text`, plus a JSON sidecar with
segments, model/config provenance and per-chunk status.

Resume-safe: finished chunk transcripts in --workdir are reused, so an
interrupted 8-hour job restarts where it stopped, never from zero.

ASR routing (owner rule): Darija -> TinyASR + fihrIA first, then
faster-whisper verify; English -> faster-whisper. TinyASR/fihrIA are
external (GPL code/weights are never bundled here); point TINYASR_BIN /
FIHRIA_BIN at local installs and `--check` reports what is available.
This tool itself runs the faster-whisper leg. State honestly in reports
which leg produced a transcript; Darija ASR is approximate — never treat
a line as an exact quote without native-ear verification.

Usage:
  python3 transcribe_vod.py --check
  python3 transcribe_vod.py VOD.mp4 --out transcript.txt --language ar
  python3 transcribe_vod.py VOD.mp4 --out transcript.txt --language en \
      --model small --workers 3 --chunk-seconds 3600
"""
import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import time

DEFAULTS = {
    "model": "small",          # Vodka/Tfue production default
    "language": "ar",          # Darija VODs; pass --language en for English
    "beam_size": 1,
    "threads": 4,              # cpu_threads per worker
    "workers": 3,
    "chunk_seconds": 3600,
    "device": "cpu",
    "compute_type": "int8",
}


def route_plan(language):
    """Owner ASR routing: which engine first, which verifies."""
    if language in ("ar", "ary", None):
        return {"first": ["TinyASR", "fihrIA"], "verify": "faster-whisper",
                "note": "Darija: TinyASR+fihrIA first, faster-whisper verify; "
                        "flag disagreements for native ear."}
    return {"first": ["faster-whisper"], "verify": None,
            "note": f"{language}: faster-whisper direct."}


def check_environment():
    """Report what ASR legs are actually available on this machine."""
    env = {"ffmpeg": shutil.which("ffmpeg"),
           "faster_whisper": None,
           "TINYASR_BIN": os.environ.get("TINYASR_BIN"),
           "FIHRIA_BIN": os.environ.get("FIHRIA_BIN")}
    try:
        import faster_whisper
        env["faster_whisper"] = getattr(faster_whisper, "__version__", "installed")
    except ImportError:
        pass
    for k in ("TINYASR_BIN", "FIHRIA_BIN"):
        if env[k] and not os.path.exists(env[k]):
            env[k] = f"{env[k]} (MISSING)"
    return env


def chunk_plan(duration_s, chunk_seconds):
    """[(index, start_s, end_s), ...] covering [0, duration_s)."""
    if duration_s <= 0 or chunk_seconds <= 0:
        raise ValueError("duration and chunk_seconds must be positive")
    plan, start, i = [], 0.0, 0
    while start < duration_s:
        plan.append((i, start, min(start + chunk_seconds, duration_s)))
        start += chunk_seconds
        i += 1
    return plan


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "json", path], capture_output=True, text=True, check=True)
    return float(json.loads(out.stdout)["format"]["duration"])


def extract_chunk(src, start, end, wav_path):
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-to", str(end),
         "-i", src, "-vn", "-ac", "1", "-ar", "16000", wav_path],
        check=True)
    return wav_path


def load_wav(path):
    """16 kHz mono WAV (what extract_chunk writes) -> float32 samples."""
    import array
    import wave
    import numpy as np
    with wave.open(path) as w:
        raw = w.readframes(w.getnframes())
    samples = array.array("h")
    samples.frombytes(raw)
    return np.array(samples, dtype=np.float32) / 32768.0


def format_ts(seconds):
    s = int(seconds)
    return f"[{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}]"


def transcribe_chunk(job):
    """One chunk: extract (if needed) + faster-whisper -> segment dicts.

    Runs in a worker process; the model is loaded per worker chunk, which
    is the price of parallelism on CPU — keep --workers modest.
    """
    (src, index, start, end, workdir, cfg) = job
    part_json = os.path.join(workdir, f"part{index}-{int(start)}-{int(end)}.json")
    if os.path.exists(part_json):  # resume: never redo finished chunks
        with open(part_json, encoding="utf-8") as fh:
            return index, json.load(fh), True
    wav = os.path.join(workdir, f"chunk{index}.wav")
    if not os.path.exists(wav):
        extract_chunk(src, start, end, wav)
    from faster_whisper import WhisperModel
    model = WhisperModel(cfg["model"], device=cfg["device"],
                         compute_type=cfg["compute_type"],
                         cpu_threads=int(cfg["threads"]))
    # Pass samples, not the path: faster-whisper's file decode (PyAV) breaks
    # on some installs (metadata_errors TypeError, seen 2026-12-31); the
    # production Vodka run hit the same and loaded the WAV manually.
    segs, info = model.transcribe(
        load_wav(wav), language=cfg["language"], beam_size=int(cfg["beam_size"]),
        vad_filter=True, condition_on_previous_text=False)
    rows = [{"start": round(start + s.start, 2), "end": round(start + s.end, 2),
             "text": s.text.strip()} for s in segs if s.text.strip()]
    part = {"index": index, "start": start, "end": end,
            "detected_language": info.language, "segments": rows}
    with open(part_json, "w", encoding="utf-8") as fh:
        json.dump(part, fh, ensure_ascii=False, indent=1)
    os.remove(wav)  # chunk WAVs are scratch; transcripts are the product
    return index, part, False


def merge_parts(parts):
    """All segments from chunk parts, sorted by absolute start."""
    rows = [r for p in parts for r in p["segments"]]
    return sorted(rows, key=lambda r: r["start"])


def render_transcript(rows, header_lines):
    lines = [f"# {h}" for h in header_lines]
    lines += [f"{format_ts(r['start'])} {r['text']}" for r in rows]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("source", nargs="?", help="VOD/live recording (any ffmpeg-readable file)")
    ap.add_argument("--out", help="output transcript .txt (JSON sidecar alongside)")
    ap.add_argument("--workdir", help="chunk/resume dir (default: <out>.parts)")
    ap.add_argument("--check", action="store_true", help="report ASR availability and exit")
    for key in ("model", "language", "device", "compute_type"):
        ap.add_argument(f"--{key.replace('_', '-')}", default=DEFAULTS[key])
    for key in ("beam_size", "threads", "workers", "chunk_seconds"):
        ap.add_argument(f"--{key.replace('_', '-')}", type=int, default=DEFAULTS[key])
    a = ap.parse_args(argv)

    if a.check:
        print(json.dumps({"environment": check_environment(),
                          "route_darija": route_plan("ar"),
                          "route_english": route_plan("en")},
                         ensure_ascii=False, indent=1))
        return 0
    if not a.source or not a.out:
        ap.error("source and --out are required (or use --check)")

    cfg = {k: getattr(a, k) for k in DEFAULTS}
    workdir = a.workdir or (a.out + ".parts")
    os.makedirs(workdir, exist_ok=True)
    duration = probe_duration(a.source)
    plan = chunk_plan(duration, cfg["chunk_seconds"])
    print(f"{a.source}: {duration:.0f}s, {len(plan)} chunk(s), "
          f"route={route_plan(cfg['language'])}", file=sys.stderr)

    t0 = time.time()
    jobs = [(a.source, i, s, e, workdir, cfg) for i, s, e in plan]
    parts, resumed = {}, 0
    with concurrent.futures.ProcessPoolExecutor(max_workers=cfg["workers"]) as pool:
        for index, part, was_resumed in pool.map(transcribe_chunk, jobs):
            parts[index] = part
            resumed += was_resumed
            print(f"chunk {index}: {len(part['segments'])} segments"
                  f"{' (resumed)' if was_resumed else ''}", file=sys.stderr, flush=True)

    rows = merge_parts([parts[i] for i in sorted(parts)])
    header = [
        f"Transcript of {os.path.basename(a.source)} ({duration:.0f}s)",
        f"faster-whisper {cfg['model']} {cfg['compute_type']} {cfg['device']}, "
        f"language={cfg['language']}, beam={cfg['beam_size']}, vad_filter, "
        f"condition_on_previous_text=False, chunks={len(plan)}x{cfg['chunk_seconds']}s",
        f"ASR route: {route_plan(cfg['language'])['note']}",
        "ASR is approximate (Darija especially) - do NOT treat lines as exact "
        "quotes; verify names/amounts/intentions by ear.",
    ]
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(render_transcript(rows, header))
    sidecar = {"source": a.source, "duration_s": duration, "config": cfg,
               "route": route_plan(cfg["language"]),
               "environment": check_environment(),
               "chunks": len(plan), "resumed_chunks": resumed,
               "segments": rows}
    with open(a.out + ".json", "w", encoding="utf-8") as fh:
        json.dump(sidecar, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"out": a.out, "segments": len(rows), "chunks": len(plan),
                      "resumed_chunks": resumed,
                      "wall_s": round(time.time() - t0, 1)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
