#!/usr/bin/env python3
"""Hybrid highlight prefilter: transcript-first vs multimodal-first vs hybrid.

Extracted 2026-12-24 from the viral-clipping hybrid benchmark prototype
(see ../PROVENANCE.md). The reusable scoring core is preserved with its
original weights; the prototype's top-level SAMPLE-episode build, rendering
and QA-sheet code, and all hardcoded workspace paths, are NOT carried over.
Paths, windows and keyword lists are arguments/config here.

Arms compared on the same source:
  A transcript-first   semantic score over every window (needs segments)
  B multimodal-first   audio/visual signals only, no transcript
  C hybrid             multimodal prefilter -> semantic rerank of candidates
                       (in production, transcribe only the candidates)

Signals are sampled at 2 Hz: per-0.5s audio RMS in dB, per-frame mean
absolute gray-frame difference (motion), and a cut flag (motion > 18).
Scores are weak ordering signals only -- heuristic score is neither
measured confidence nor audience performance. Editorial selection still
requires the rubric in ../prompts/ and independent QA.

Stdlib only. Signal extraction shells out to ffmpeg/ffprobe (on PATH or
configured); scoring and the --signals JSON path need neither.
"""
import argparse
import array
import json
import math
import re
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

# Weak semantic markers from the prototype (FR/EN/AR mix). Configure per
# language/market via config "keywords"; never treat as universal rules.
DEFAULT_KEYWORDS = [
    "problème", "problem", "tension", "hasard", "vend", "déclic",
    "pipeline", "booking", "objection", "proof", "authority",
    "distribution", "نوبتي", "البرد", "قاتلني", "قتلني", "forty", "dix",
    "four", "chaque semaine", "every week", "never", "arrêté", "stop",
    "secret", "money", "calls",
]

DEFAULT_CONFIG = {
    "window_s": 14.0,          # candidate window length
    "step_s": 2.0,             # window step
    "start_offset_s": 0.0,     # skip this much at the head
    "end_margin_s": 0.0,       # keep windows this far from the tail
    "picks": 3,                # clips picked per arm
    "min_gap_s": 10.0,         # min distance between pick starts
    "candidates": 8,           # hybrid prefilter candidate count
    "candidate_gap_s": 6.0,    # min distance between candidate starts
    "hybrid_mm_weight": 0.45,  # C arm: multimodal vs semantic weight
    "keywords": None,          # None -> DEFAULT_KEYWORDS
    "ffmpeg": "ffmpeg",
    "ffprobe": "ffprobe",
}


def _clip(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def _mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def _pstdev(xs):
    if not xs:
        return 0.0
    m = _mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def windows(duration, step=2.0, win=14.0, start_offset=0.0, end_margin=0.0):
    """Candidate (start, end) windows over a source of `duration` seconds."""
    out, s = [], float(start_offset)
    last = duration - end_margin - win
    while s < last:
        out.append((s, s + win))
        s += step
    return out


def mm_score(db, motion, cuts, s, e, rate=2.0):
    """Multimodal score of window [s, e) from 2 Hz signal series.

    db: per-sample audio RMS dB; motion: per-sample frame-diff mean;
    cuts: per-sample 0/1 cut flags. Original prototype weights:
    energy .30, dynamics .25, peak .20, visual .15, cuts .10.
    """
    i0, i1 = int(s * rate), int(e * rate)
    a, m, c = db[i0:i1], motion[i0:i1], cuts[i0:i1]
    if not a:
        return 0.0
    energy = _clip((_mean(a) + 28) / 14)
    dynamics = _clip(_pstdev(a) / 7)
    peak = _clip((max(a) + 12) / 12)
    vis = _clip(_mean(m) / 6) if m else 0.0
    cut = _clip(sum(c) / 3) if c else 0.0
    return 0.30 * energy + 0.25 * dynamics + 0.20 * peak + 0.15 * vis + 0.10 * cut


def _seg_bounds(seg):
    return seg.get("start", seg.get("s", 0.0)), seg.get("end", seg.get("e", 0.0))


def sem_score(segments, s, e, keywords=None):
    """Weak semantic score of window [s, e) over transcript segments.

    Segments: [{"start"/"s", "end"/"e", "text"}]. Returns (score, text).
    Keyword/number/punctuation hits are capped weak signals, per the
    editorial rubric -- ordering only, never selection evidence.
    """
    keys = DEFAULT_KEYWORDS if keywords is None else keywords
    inside = [x for x in segments if _seg_bounds(x)[0] < e and _seg_bounds(x)[1] > s]
    txt = " ".join(x.get("text", "") for x in inside)
    low = txt.lower()
    sc = 0.16 * sum(k.lower() in low for k in keys)
    sc += 0.18 * ("?" in txt or "؟" in txt) + 0.14 * ("!" in txt)
    sc += 0.10 * bool(re.search(r"\d|dix|four|forty|une seule|one ", low))
    sc += 0.25 * _clip(len(txt.split()) / 45)          # substance
    sc += 0.15 * _clip(len(inside) / 4)
    return min(sc, 1.2), txt


def pick(scored, k=3, min_gap=10.0):
    """Greedy top-k (score, start, end) with min start separation,
    returned in chronological order."""
    out = []
    for sc, s, e in sorted(scored, reverse=True):
        if all(abs(s - o[1]) >= min_gap for o in out):
            out.append((sc, s, e))
        if len(out) == k:
            break
    return sorted(out, key=lambda x: x[1])


def iou(p, q):
    """Overlap agreement (intersection/union of covered seconds) of two
    pick lists of (score, start, end)."""
    inter = sum(max(0.0, min(e1, e2) - max(s1, s2))
                for _, s1, e1 in p for _, s2, e2 in q)
    union = sum(e - s for _, s, e in p) + sum(e - s for _, s, e in q) - inter
    return round(inter / union, 3) if union else 0


def _rounded(picks):
    return [{"score": round(float(sc), 3), "start": round(float(s), 1),
             "end": round(float(e), 1)} for sc, s, e in picks]


def compare_arms(duration, db, motion, cuts, segments=None, config=None):
    """Run arms A/B/C over precomputed signals. Arm A and the semantic
    half of C need `segments`; without them A is reported as skipped and
    C degrades to the multimodal prefilter order (labelled as such)."""
    cfg = {**DEFAULT_CONFIG, **(config or {})}
    wins = windows(duration, cfg["step_s"], cfg["window_s"],
                   cfg["start_offset_s"], cfg["end_margin_s"])
    arms = {}

    t = time.time()
    if segments:
        scored = [(sem_score(segments, s, e, cfg["keywords"])[0], s, e)
                  for s, e in wins]
        arms["A_transcript"] = {
            "picks": _rounded(pick(scored, cfg["picks"], cfg["min_gap_s"])),
            "sel_t": round(time.time() - t, 3),
            "asr_minutes_needed": round(duration / 60, 2)}
    else:
        arms["A_transcript"] = {"picks": [], "skipped": "no segments supplied"}

    t = time.time()
    mm = [(mm_score(db, motion, cuts, s, e), s, e) for s, e in wins]
    arms["B_multimodal"] = {
        "picks": _rounded(pick(mm, cfg["picks"], cfg["min_gap_s"])),
        "sel_t": round(time.time() - t, 3), "asr_minutes_needed": 0}

    t = time.time()
    cand = pick(mm, cfg["candidates"], cfg["candidate_gap_s"])
    w = cfg["hybrid_mm_weight"]
    if segments:
        scored = [(w * msc + (1 - w) * sem_score(segments, s, e, cfg["keywords"])[0], s, e)
                  for msc, s, e in cand]
        note = None
    else:
        scored = list(cand)
        note = "no segments: C is prefilter order only, not hybrid rerank"
    arms["C_hybrid"] = {
        "picks": _rounded(pick(scored, cfg["picks"], cfg["min_gap_s"])),
        "sel_t": round(time.time() - t, 3),
        "asr_minutes_needed": round(sum(e - s for _, s, e in cand) / 60, 2),
        "candidates": _rounded(cand)}
    if note:
        arms["C_hybrid"]["note"] = note

    raw = {k: [(p["score"], p["start"], p["end"]) for p in v["picks"]]
           for k, v in arms.items()}
    agreement = {f"{a}~{b}": iou(raw[a], raw[b])
                 for a in raw for b in raw if a < b and raw[a] and raw[b]}
    return {"duration": round(float(duration), 1), "rights": {"status": "unknown-no-use"}, "config": cfg,
            "arms": arms, "agreement_iou": agreement}


# --- Signal extraction (ffmpeg/ffprobe; paths are arguments) ----------------

def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{cmd[0]} failed: {r.stderr[-800:]}")
    return r


def probe_duration(path, ffprobe="ffprobe"):
    r = _run([ffprobe, "-v", "error", "-show_entries", "format=duration",
              "-of", "csv=p=0", str(path)])
    return float(r.stdout.strip())


def extract_signals(media_path, workdir=None, ffmpeg="ffmpeg", ffprobe="ffprobe"):
    """Extract 2 Hz {duration, db, motion, cuts} from a media file.

    Audio: mono 16 kHz WAV, RMS dB per 0.5 s. Video: 2 fps 160x90 gray
    frames, mean abs diff vs previous frame; cut flag at motion > 18.
    Intermediate files go to `workdir` or a temporary directory.
    """
    duration = probe_duration(media_path, ffprobe)
    tmp = None
    if workdir is None:
        tmp = tempfile.TemporaryDirectory(prefix="clipping-signals-")
        workdir = tmp.name
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    try:
        wav_path = work / "audio_16k.wav"
        _run([ffmpeg, "-y", "-v", "error", "-i", str(media_path),
              "-ac", "1", "-ar", "16000", str(wav_path)])
        with wave.open(str(wav_path)) as w:
            sr, n = w.getframerate(), w.getnframes()
            samples = array.array("h")
            samples.frombytes(w.readframes(n))
        hop = int(sr * 0.5)
        db = []
        for i in range(len(samples) // hop):
            seg = samples[i * hop:(i + 1) * hop]
            rms = math.sqrt(sum((x / 32768) ** 2 for x in seg) / len(seg) + 1e-9)
            db.append(round(20 * math.log10(rms + 1e-9), 3))

        raw_path = work / "frames_gray.raw"
        _run([ffmpeg, "-y", "-v", "error", "-i", str(media_path),
              "-vf", "fps=2,scale=160:90,format=gray",
              "-f", "rawvideo", str(raw_path)])
        raw = raw_path.read_bytes()
        size = 160 * 90
        nf = len(raw) // size
        motion = [0.0] * nf
        for i in range(1, nf):
            a = raw[(i - 1) * size:i * size]
            b = raw[i * size:(i + 1) * size]
            motion[i] = round(sum(abs(x - y) for x, y in zip(a, b)) / size, 3)
        cuts = [1 if m > 18 else 0 for m in motion]
        return {"duration": round(duration, 3), "rate_hz": 2.0,
                "db": db, "motion": motion, "cuts": cuts}
    finally:
        if tmp is not None:
            tmp.cleanup()


def load_segments(path):
    """Segments JSON: a list, or {"segments": [...]}, of
    {"start"/"s", "end"/"e", "text"} objects."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["segments"] if isinstance(data, dict) else data


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Hybrid highlight prefilter (arms A/B/C) -> JSON")
    ap.add_argument("--source", help="media file to extract signals from")
    ap.add_argument("--signals", help="precomputed signals JSON "
                    "{duration, db, motion, cuts} (no ffmpeg needed)")
    ap.add_argument("--segments", help="transcript segments JSON (arms A/C)")
    ap.add_argument("--config", help="config JSON overriding DEFAULT_CONFIG keys")
    ap.add_argument("--workdir", help="directory for intermediate signal files")
    ap.add_argument("--out", help="write result JSON here (default: stdout)")
    args = ap.parse_args(argv)
    if bool(args.source) == bool(args.signals):
        ap.error("give exactly one of --source / --signals")

    config = (json.loads(Path(args.config).read_text(encoding="utf-8"))
              if args.config else {})
    config = {k: v for k, v in config.items() if not k.startswith("_")}
    unknown = set(config) - set(DEFAULT_CONFIG)
    if unknown:
        ap.error(f"unknown config keys: {sorted(unknown)}")

    if args.signals:
        sig = json.loads(Path(args.signals).read_text(encoding="utf-8"))
    else:
        cfg = {**DEFAULT_CONFIG, **config}
        sig = extract_signals(args.source, args.workdir,
                              cfg["ffmpeg"], cfg["ffprobe"])
    segments = load_segments(args.segments) if args.segments else None
    result = compare_arms(sig["duration"], sig["db"], sig["motion"],
                          sig["cuts"], segments, config)
    text = json.dumps(result, ensure_ascii=False, indent=1)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
