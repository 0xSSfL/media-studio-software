#!/usr/bin/env python3
"""Selective ASR via faster-whisper (optional dependency), JSON segments+words.

The module imports with the standard library only; numpy and faster-whisper
are imported lazily inside main()/load_wav() so `--help`, config handling and
WAV loading work (and tests pass) without them installed.

Usage:
  python3 asr.py --model-dir MODEL_DIR --out OUT.json [--language ar]
                 [--initial-prompt "..."] [--preset darija] WAV [WAV...]
  python3 asr.py --config config.json --model-dir ... --out ... WAV...

Language/prompt are NOT hardcoded: default is auto-detect with no prompt.
`--preset darija` applies the original Moroccan Darija settings
(language="ar" + Darija initial prompt); explicit flags/config override it.
Any CTranslate2 Whisper model dir works; model weights are never bundled.
Output file: {wav_path: {lang, lang_p, wall_s, segments:[{start,end,text,
words:[{w,s,e,p}]}]}}. Stdout: one JSON summary. Progress goes to stderr.
"""
import argparse
import array
import json
import os
import sys
import time
import wave

PRESETS = {
    "darija": {
        "language": "ar",
        "initial_prompt": "الدارجة المغربية، ويكيبيديا بالدارجة، المغرب، الكتابة بالدارجة.",
    },
}

DEFAULTS = {
    "language": None,          # None = auto-detect
    "initial_prompt": None,
    "beam_size": 1,
    "threads": 2,
    "device": "cpu",
    "compute_type": "int8",
    "word_timestamps": True,
    "vad_filter": True,
}


def resolve_config(cli: dict, config: dict | None = None) -> dict:
    """Merge DEFAULTS <- preset <- config file section <- explicit CLI values.

    `cli` values of None mean "not set on the command line".
    """
    cfg = dict(DEFAULTS)
    preset = cli.get("preset") or (config or {}).get("preset")
    if preset:
        if preset not in PRESETS:
            raise ValueError(f"unknown preset {preset!r}; known: {sorted(PRESETS)}")
        cfg.update(PRESETS[preset])
    for src in (config or {}, cli):
        for k, v in src.items():
            if k in cfg and v is not None:
                cfg[k] = v
    return cfg


def load_wav(path):
    """Load a WAV as mono float samples in [-1, 1].

    Returns a numpy float32 array when numpy is available (what
    faster-whisper expects), otherwise a stdlib array('f').
    """
    with wave.open(path) as w:
        n, ch, sw = w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    try:
        import numpy as np
    except ImportError:
        np = None
    if np is not None:
        dt = {1: np.uint8, 2: np.int16, 4: np.int32}[sw]
        a = np.frombuffer(raw, dtype=dt).astype(np.float32)
        if sw == 2:
            a /= 32768.0
        elif sw == 4:
            a /= 2147483648.0
        else:
            a = (a - 128) / 128.0
        if ch > 1:
            a = a.reshape(-1, ch).mean(axis=1)
        return np.ascontiguousarray(a)
    code, scale, offset = {1: ("B", 128.0, 128.0), 2: ("h", 32768.0, 0.0),
                           4: ("i", 2147483648.0, 0.0)}[sw]
    samples = array.array(code)
    samples.frombytes(raw)
    out = array.array("f", ((s - offset) / scale for s in samples))
    if ch > 1:
        out = array.array("f", (sum(out[i:i + ch]) / ch
                                for i in range(0, len(out) - ch + 1, ch)))
    return out


def transcribe_files(model_dir, files, cfg, out_path):
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise SystemExit(json.dumps({
            "error": "faster-whisper not installed; install requirements.lock.txt "
                     f"to run ASR ({e})"}))
    model = WhisperModel(model_dir, device=cfg["device"],
                         compute_type=cfg["compute_type"],
                         cpu_threads=int(cfg["threads"]))
    res = {}
    for f in files:
        t = time.time()
        segs, info = model.transcribe(
            load_wav(f), language=cfg["language"],
            beam_size=int(cfg["beam_size"]),
            word_timestamps=bool(cfg["word_timestamps"]),
            vad_filter=bool(cfg["vad_filter"]),
            initial_prompt=cfg["initial_prompt"])
        rows = []
        for s in segs:
            rows.append({
                "start": round(s.start, 2), "end": round(s.end, 2),
                "text": s.text.strip(),
                "words": [{"w": w.word, "s": round(w.start, 2),
                           "e": round(w.end, 2), "p": round(w.probability, 3)}
                          for w in (s.words or [])]})
            print(f, rows[-1]["start"], rows[-1]["text"],
                  file=sys.stderr, flush=True)
        res[f] = {"lang": info.language,
                  "lang_p": round(info.language_probability, 3),
                  "wall_s": round(time.time() - t, 1), "segments": rows}
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="Selective ASR (faster-whisper), JSON out.")
    ap.add_argument("files", nargs="+", help="WAV file(s) to transcribe")
    ap.add_argument("--model-dir", required=True,
                    help="CTranslate2 Whisper model directory (not bundled)")
    ap.add_argument("--out", required=True, help="output JSON path")
    ap.add_argument("--config", help="JSON config file; uses its 'asr' section")
    ap.add_argument("--preset", choices=sorted(PRESETS),
                    help="named language/prompt preset (explicit flags win)")
    ap.add_argument("--language", help="language code, e.g. ar (default: auto-detect)")
    ap.add_argument("--initial-prompt", help="decoder initial prompt")
    ap.add_argument("--beam-size", type=int)
    ap.add_argument("--threads", type=int,
                    default=int(os.environ["ASR_THREADS"]) if "ASR_THREADS" in os.environ else None)
    ap.add_argument("--device")
    ap.add_argument("--compute-type")
    a = ap.parse_args(argv)
    config = {}
    if a.config:
        with open(a.config, encoding="utf-8") as fh:
            config = json.load(fh).get("asr", {})
    if "ASR_BEAM" in os.environ and a.beam_size is None:
        a.beam_size = int(os.environ["ASR_BEAM"])
    cli = {"preset": a.preset, "language": a.language,
           "initial_prompt": a.initial_prompt, "beam_size": a.beam_size,
           "threads": a.threads, "device": a.device,
           "compute_type": a.compute_type}
    cfg = resolve_config(cli, config)
    res = transcribe_files(a.model_dir, a.files, cfg, a.out)
    print(json.dumps({"out": a.out, "files": len(res),
                      "segments": sum(len(v["segments"]) for v in res.values()),
                      "language": cfg["language"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
