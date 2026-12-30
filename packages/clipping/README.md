# clipping

Reusable clipping primitives extracted from the viral-clipping project
(owner-approved consolidation, 2026-12-24; see `PROVENANCE.md`).
Deterministic tools only: they return measurements/candidates with
provenance. Editorial judgement — which moment is actually worth clipping —
is the agent/human layer, governed by `prompts/moment-selection-rubric.md`
and `prompts/editing-playbook.md`. A heuristic score is never confidence
and never audience performance.

Rights default: `unknown-no-use`. Run this only on original, licensed or
authorised material; record source + rights status with every output.

## Contents

| Path | What |
|---|---|
| `src/clipmint_components.py` | Selection/QA primitives: highlight scoring with in-boundary signals, signal provenance (autonomous/manual/unknown), silence classification (uncertain by default), diarization↔face association, active-speaker selection, caption grouping (width/CPS/non-overlap), cut normalisation + timestamp remapping, loudness parse/validate. Clean-room reimplementation of separable Clipmint (MIT) concepts — attribution in file header and `PROVENANCE.md`; the Clipmint app is not vendored. |
| `src/quality_gate.py` | Mandatory source/output quality gate (JarlSpunk lesson, owner-approved corrected excerpt 2026-12-24; audio/role policy hardened 2026-12-25 after independent review): highest authorized native quality, native fps, no crop-upscale/re-encode waste, CRF18 master / >=720p CRF20-22 review. **ffprobe-verified**: probes the actual source/output files (resolution/fps/duration/codec/bitrate **and audio stream**); caller supplies only declared intent (`--native-height`, `--crop-width`, `--role`, `--expected-duration`, explicit `--allow-silent`/`--allow-fps-increase`/`--allow-reframe` exceptions, recorded in evidence). Master must preserve source height (downscale = review), fps must neither drop nor inflate, undeclared aspect change fails, and the output is **fully decoded** with loudness/true-peak measured (default −16±1 LUFS, ≤−1.5 dBTP; missing/silent-undeclared/truncated audio fails). Exit 1 blocks. Limits: effective cadence (unique frames) and encoder CRF are not directly ffprobe-measurable — covered only indirectly via fps + bits/pixel/frame; source is probed, not fully decoded; no CI enforcement yet. |
| `src/package_clip.py` | Packaging step and the gate's real workflow caller: runs `quality_gate.py` on the actual files, copies the output + writes `quality-gate.json` evidence into the package dir only on PASS; on FAIL exits 1 and writes no package (blocks delivery). |
| `src/hybrid.py` | Multimodal prefilter: 2 Hz audio/visual signals → candidate windows → arms A (transcript-first) / B (multimodal-first) / C (hybrid rerank) comparison, JSON in/out. |
| `src/clip_studio/` | Smart Clip Studio scripts: `breakdown.py` (scene/audio/silence/chat fusion -> ranked windows), `build_edit.py` (edit.json -> reproducible render, -14 LUFS), `listen_back.py` (loudness/dead-air/black/freeze/native-fps QA gate), `live_watcher.py` (go-live poll, recording, chat-velocity triggers; watchlist via `CLIP_STUDIO_CREATORS` JSON, data dir via `CLIP_STUDIO_ROOT`). See `src/clip_studio/README.md`. |
| `prompts/style-cards/` | Clean-room measured winner grammar (heistsdaily, vodka-raid). |
| `prompts/moment-selection-rubric.md` | Operational editorial rubric: hard gates, scored dimensions, format decision, title/hook rules. |
| `prompts/editing-playbook.md` | Operational selection/editing/QA rules per format (podcast, interview, streamer, Darija livestream, reaction, Arabic podcast). |
| `config.example.json` | Placeholder config for `hybrid.py` (no episode config). |
| `requirements.lock.txt` | Pinned *optional* ASR stack (faster-whisper). Core is stdlib-only. |
| `tests/` | unittest suite, stdlib-only. |

Known limits: upstream face/speaker signals remain caller-supplied. Clip Studio now includes an opt-in chat-velocity/live watcher and editing diagnostics, with no live run or production deployment implied by source integration. OCR/HUD, full diarization, rights-cleared VOD ingest and production face tracking remain separate gaps. [Regional temporal and audio diagnostics](../media_intelligence/README.md) are opt-in, not artistic or native-language approval. [ASR router](src/asr_router/README.md) is a development adapter, not a proven complete autonomous clipping pipeline.
Selective ASR itself lives outside this package for now — transcribe hybrid
candidate windows with faster-whisper (pinned in `requirements.lock.txt`)
or any ASR that emits the segments JSON below.

## Install

Core: Python 3.12+, nothing to install. `hybrid.py --source` additionally
needs `ffmpeg`/`ffprobe` on PATH (or set `ffmpeg`/`ffprobe` in config);
`quality_gate.py`/`package_clip.py` need `ffmpeg`+`ffprobe` on PATH
(decode/loudness verification fails closed without them).
Optional: Pillow for measured rendered caption width in
`clipmint_components.measure_text_width` (falls back to a labelled
char-width estimate without it); the pinned ASR stack for transcription:

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.lock.txt
```

## Test

```sh
python3 -m unittest discover -s tests -v
```

## Usage — hybrid prefilter (CLI / JSON)

From a media file (extracts signals with ffmpeg):

```sh
python3 src/hybrid.py --source SOURCE.mp4 \
    --segments segments.json --config config.json --out result.json
```

From precomputed signals (no ffmpeg; e.g. signals cached by an earlier run):

```sh
python3 src/hybrid.py --signals signals.json --segments segments.json
```

Inputs:

- `signals.json`: `{"duration": 888.0, "db": [...], "motion": [...], "cuts": [...]}`
  — 2 Hz series: per-0.5 s audio RMS dB, per-frame gray frame-diff mean,
  0/1 cut flags.
- `segments.json`: `[{"start": 12.0, "end": 18.5, "text": "..."}]`
  (`s`/`e` keys also accepted; a `{"segments": [...]}` wrapper works too).
  Optional — without it arm A is skipped and arm C is labelled as
  prefilter-order only.
- `config.json`: any subset of `config.example.json` keys (window/step,
  picks, gaps, candidate count, hybrid weight, per-language `keywords`,
  ffmpeg paths). Unknown keys are rejected; `_`-prefixed keys are comments.

Output JSON:

```json
{
  "duration": 888.0,
  "config": { "...effective config..." },
  "arms": {
    "A_transcript": {"picks": [{"score": 0.91, "start": 120.0, "end": 134.0}],
                     "sel_t": 0.01, "asr_minutes_needed": 14.8},
    "B_multimodal": {"picks": ["..."], "sel_t": 0.02, "asr_minutes_needed": 0},
    "C_hybrid":     {"picks": ["..."], "candidates": ["..."],
                     "asr_minutes_needed": 1.87}
  },
  "agreement_iou": {"A_transcript~B_multimodal": 0.12}
}
```

`asr_minutes_needed` is ASR minutes still needed (selective-ASR saving): arm C only needs candidate
windows transcribed, arm A needs the whole source.

## Usage — components (library)

```python
import sys; sys.path.insert(0, "src")
from clipmint_components import local_clips, caption_groups, validate_loudness

segments = [{"s": 0, "e": 9, "text": "Why does this work? The secret is timing."},
            {"s": 10, "e": 19, "text": "We tested 100 videos and it doubled."}]
clips = local_clips(segments, lo=15, hi=40, count=2, language="en")
# Non-English: pass language= and hook_words=/filler_words= for that
# language; English keyword rules never apply silently to other languages.

groups = caption_groups([{"w": "hello", "s": 0.0, "e": 0.4},
                         {"w": "world", "s": 0.4, "e": 0.8}], per=2)
qa = validate_loudness({"integrated_lufs": -16.2, "true_peak_db": -1.8})
# Missing measurement = FAIL (unverified), never a pass.
```

## Moment-selection workflow (agent)

1. **Rights gate first.** Source must be original/licensed/authorised with
   evidence recorded; otherwise stop (`unknown-no-use`).
2. **Prefilter.** Run `hybrid.py --source` (arm B/C candidates). For
   podcast/interview, semantic-first is also valid; for gaming/livestream,
   audio/visual-first. Transcription is selective, never mandatory upfront.
3. **Transcribe candidates only** (faster-whisper or equivalent), correct
   captions editorially (names/numbers exact; Darija RTL human-corrected,
   uncertain words flagged, never fabricated).
4. **Editorial selection.** Apply `prompts/moment-selection-rubric.md` hard
   gates + scored dimensions with cited evidence per candidate; choose
   boundaries (hook line → payoff), format (vertical/horizontal/dual),
   title/hook. Use `local_clips`/`score_assessment` as weak ordering input
   only; keep heuristic score, confidence and audience performance separate.
5. **Edit** per `prompts/editing-playbook.md` (subtraction + emphasis;
   preserve original speakers/voices/reactions/context; meaningful silence
   protected — `classify_silences` uncertain ≠ removable).
6. **Independent QA.** Critic pass: standalone test, contextual integrity,
   title accuracy, caption accuracy, loudness measured on the rendered
   file (`measure_audio_loudness` + `validate_loudness`), provenance
   disclosed (`provenance_report`: autonomous vs manual decisions).
7. **Packaging (quality gate enforced).** Package through
   `python3 src/package_clip.py --source SRC --output OUT --dest PACKAGE_DIR
   [--native-height N] [--crop-width N] [--role master|review]
   [--expected-duration S] [--allow-silent] [--allow-fps-increase]
   [--allow-reframe]`. Silent/fps-inflated/reframed deliveries pass only
   when explicitly declared; the declaration is recorded in
   `quality-gate.json` intent alongside measured audio/decode facts. It ffprobe-verifies the actual media via
   `quality_gate.py` and blocks delivery on FAIL (exit 1, no package
   written); on PASS the package contains the output + `quality-gate.json`
   measured evidence. Delivering outside this path bypasses the gate —
   there is no CI enforcement yet.
8. **Evidence per clip:** source + rights, timestamps, selection signals,
   why this moment, autonomous vs manual, processing time/cost, QA
   PASS/FAIL per dimension. No virality claims.

### Delivery audio gate (strict, single-stream)

For an ambiguous multi-video or multi-audio container, explicitly select/remux
the intended authorized tracks before packaging. The gate probes and decodes
the same single video/audio streams, rejects internal decoded audio timestamp
gaps/overlaps, and checks start/end with a bounded encoder/frame-padding
tolerance (never a percentage of runtime). `--allow-silent` permits omission of
the audio stream only; present audio must still satisfy measured loudness and
true-peak limits. Expected editorial duration has fixed 0.5-second slack. When video stream
duration/start is missing, the gate uses the selected video packet PTS span
(or fails unverified), never a potentially longer container audio duration.
