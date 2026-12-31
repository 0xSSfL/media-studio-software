# Transcription tools — transcribe the live before clipping it

Owner rule (2026-12-31): **the Studio clipping pipeline transcribes lives.**
No clip, opening, title or thumbnail before the full stream is understood
from transcript + frames + chat (`skills/clipping/SKILL.md` §1). These are
the reusable tools for that step — they live in git, not as one-off scripts
next to a VOD. Transcripts themselves are production assets: save each one
as an individual file in Drive `Studio/01-Clipping/<Streamer>/...`, never
ZIP-only, never committed here.

## Tools

| Tool | What |
|---|---|
| `transcribe_vod.py` | Full VOD/live → chunked parallel faster-whisper → merged `[H:MM:SS]` transcript + JSON sidecar (segments, config, route, provenance). Resume-safe per chunk. |
| `packages/media_intelligence/asr.py` | Selective short-segment ASR (JSON segments + word timestamps, `--preset darija`) for candidate verification/captions. |

## ASR routing (owner decision)

- **Darija:** TinyASR + fihrIA first, faster-whisper verify. TinyASR/fihrIA
  are external installs (GPL code/weights are never bundled in this repo);
  point `TINYASR_BIN` / `FIHRIA_BIN` at them. Benchmarks (2026-12-28):
  fihrIA WER 6.7% vs faster-whisper turbo 8.9% vs small 42.3% on the same
  Darija sample; TinyASR 8.9% at RTF .049. Overlapping Darija+French
  misroutes — flag disagreements/low-confidence for the native ear.
- **English (Tfue):** faster-whisper direct.
- Machine transcript = draft. Never quote a line, name, amount or intention
  ASR did not verify; certified transcript needs cross-engine agreement or
  native review of disagreements.

## Install

```sh
pip install -r tools/transcription/requirements.txt   # faster-whisper, pinned
# ffmpeg + ffprobe on PATH (system package)
python3 tools/transcription/transcribe_vod.py --check  # what legs exist here
```

Model weights download on first use (`small` ≈ 500 MB, cached by
faster-whisper/HF) and are never committed.

## Run

```sh
# Darija VOD (Vodka/Bougassaa/Ilyas), production defaults: small/int8/cpu
python3 tools/transcription/transcribe_vod.py vod.mp4 \
    --out transcript-vod.txt --language ar

# English VOD (Tfue)
python3 tools/transcription/transcribe_vod.py vod.mp4 \
    --out transcript-vod.txt --language en

# Faster draft / weaker machine
python3 tools/transcription/transcribe_vod.py vod.mp4 \
    --out transcript-vod.txt --model base --workers 2 --threads 2
```

Output: `transcript-vod.txt` (provenance header + `[H:MM:SS] text` lines,
absolute VOD timestamps) and `transcript-vod.txt.json` (segments + config +
route + environment). Chunk parts in `transcript-vod.txt.parts/` make reruns
resume instead of restarting; delete that dir only after the merged
transcript is saved to Drive.

Defaults come from the 2026-12-31 Vodka 8h production run: `small`, int8,
CPU, beam 1, VAD filter, `condition_on_previous_text=False` (prevents
hallucination loops on shouting/game audio), 1-hour chunks, 3 workers ×
4 threads. Casino/slots segments are excluded from clipping, but the
transcript covers the full VOD so story context is never guessed.

## Tests

```sh
python3 -m unittest discover -s tools/transcription/tests
```
