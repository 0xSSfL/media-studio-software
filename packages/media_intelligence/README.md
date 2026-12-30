# media_intelligence

Shared deterministic media tools for `media-studio-software`: channel/video/
comment evidence, technical QA, scene extraction, selective ASR, RTL ASS
captions, editorial slides, and discovery merge/scoring. Any authorised
agent (or human) can invoke them through the CLI/JSON interfaces below —
no agent-platform dependency. Provenance of every file: `PROVENANCE.md`.

**Rights:** tools measure and transform; they grant no rights. Source
material defaults to `unknown-no-use` — only produce/publish from original,
licensed or authorised material, with owner approval gates respected.

## Install

Core needs only **Python 3.12 (stdlib; 3.10+ untested)** and **ffmpeg/ffprobe** on `PATH`:

```bash
cd packages/media_intelligence
python3 smi.py --help
python3 -m unittest discover -s tests   # stdlib + ffmpeg if present
```

Optional features need pinned extras (install only what you use):

```bash
pip install -r requirements.lock.txt    # Pillow, numpy, faster-whisper stack
```

| Feature | Needs |
|---|---|
| `smi.py catalogue/comments`, `captions.py`, `merge_score.py` | stdlib only |
| `smi.py video`, `qa_runner.py` probe/scans/loudnorm | ffmpeg/ffprobe |
| `qa_runner.py` motion metrics | + numpy |
| `design.py` slide rendering | + Pillow (with libraqm for RTL) + fonts (see config) |
| `asr.py` transcription | + faster-whisper stack + a CTranslate2 Whisper model dir (never bundled) |
| `extract-scenes.sh` | ffmpeg, zip, node, yt-dlp (below) |

### yt-dlp (not bundled)

`extract-scenes.sh` uses yt-dlp **2026.12.12** (official standalone release,
Unlicense; some bundled parts GPL/MIT/ISC). The binary is deliberately not
committed. Download that pinned release from the yt-dlp project's GitHub
releases, then either put `yt-dlp` on `PATH` or point the script at it:

```bash
YT_DLP=/path/to/yt-dlp ./extract-scenes.sh <url> <output-dir> [report.md]
```

## Configuration

`cp config.example.json config.json` and edit. Sections: `asr`, `captions`,
`design`. CLI flags override config; config overrides presets/defaults.
No credentials belong in config. Binary overrides via env:
`SMI_FFMPEG`/`SMI_FFPROBE`, `QA_FFMPEG`/`QA_FFPROBE`, `YT_DLP`,
`SCENE_THRESHOLD`, `MAX_HEIGHT`, `ASR_THREADS`, `ASR_BEAM`.

## Tools

Every CLI prints **one JSON object to stdout** (progress/errors to stderr,
except `smi.py`, whose stdout is the evidence envelope).

### `smi.py` — evidence envelope (catalogue / video / comments)

```bash
python3 smi.py catalogue catalogue.json --reference 2026-12-24T00:00:00
python3 smi.py video clip.mp4 --scene-threshold 0.35
python3 smi.py comments video.info.json
```

Inputs are files you already pulled (e.g. yt-dlp `--flat-playlist -J` /
`--write-comments` JSON); `smi.py` itself does no network access.
Envelope (`schema: "smi/1"`):

```json
{
  "schema": "smi/1",
  "capability": "video-forensics | channel-catalogue | comments",
  "deterministic": true,
  "provenance": {"tool": "...", "inputs": [{"path": "...", "sha256": "..."}],
                 "observed_at": "ISO-8601 UTC", "parameters": {}},
  "confidence": "measured | derived | sample-limited",
  "limitations": ["caveats that must travel with the data"],
  "data": {},
  "interpretation": null
}
```

Rules: `interpretation` is filled only by the LLM/agent layer, in a separate
pass citing the envelope; heuristic scores are never confidence; sample size
and blocked pulls are data fields; views/day is lifetime÷age, not velocity;
flat-playlist view counts may be rounded; commenters are not the audience.

YouTube guard: catalogue records that are YouTube API-sourced (a
`source`/`platform` field naming YouTube, or `yt:`-prefixed ids) get raw
passthrough only — no median/total/x-median/views-per-day, input order
preserved, each row carrying `retention_expires_at` (30-day
non-authorized-data cap) — unless a `--config` JSON sets
`derived_metrics_amendment_accepted: true` (owner accepts the YouTube
derived-metrics amendment first; then derived output is labelled
`ours-not-youtube` and retention expiry still applies). Metadata access
does not authorize download or republication.

### `qa_runner.py` — technical QA (diagnostics, not quality scores)

```bash
python3 qa_runner.py video.mp4 [--baseline other.mp4] [--cuts 0,4.05] [--fps N]
```

JSON: sha256, probe, decode errors, black/freeze scans, loudnorm
(`input_i`/`input_tp`), and per-segment motion metrics (frame-diff,
duplicate frames, phase-correlation shift) when numpy is installed.
Motion streams adjacent frames (memory O(frames), not O(frames×pixels))
and timestamps use the probed `avg_frame_rate` unless `--fps` is
explicitly declared (`fps_used`/`fps_source` in the output); failed
ffmpeg scans report an `ERROR:` entry instead of looking like
"no detections", and truncated hit lists are marked.

### `extract-scenes.sh` — scene frames + contact sheets

```bash
./extract-scenes.sh <url> <output-dir> [report.md]
# -> {"scenes": N, "zip": "...-scenes-analytics.zip", "video": "..."}
```

Downloads ≤720p, extracts `scene-*.jpg` at scene score > 0.35, tiles 5×6
contact sheets, zips scenes+report (video excluded from zip).

### `asr.py` — selective ASR (faster-whisper)

```bash
python3 asr.py --model-dir /path/to/ct2-whisper --out transcript.json clip.wav
python3 asr.py --model-dir ... --out t.json --preset darija clip.wav
python3 asr.py --model-dir ... --out t.json --language fr --initial-prompt "..." a.wav b.wav
python3 asr.py --config config.json --model-dir ... --out t.json clip.wav
```

Language/prompt are parameters: default auto-detect, no prompt.
`--preset darija` = `language=ar` + Moroccan Darija initial prompt;
explicit flags/config win. Output file:
`{wav: {lang, lang_p, wall_s, segments: [{start, end, text, words: [{w,s,e,p}]}]}}`.
Measured caveat from production use: Darija WER ≈ 33% and slower-than-realtime
on a small VM — transcribe selectively (candidate windows), captions-first
where platform captions exist.

### `language_bridge.py` — language routing + Darija adapter + timing bridge

Stdlib-only decision/record layer (no ASR run, no download): per-segment
routing (`ary` Darija kept distinct from `ar` MSA; code-switch and
low-confidence go to dual-compare, never a guess), a replaceable
`DarijaAdapter` interface with provenance-stamping output validation
(unclaimed word timestamps/confidence are stripped and flagged), a
phrase-level timestamp bridge (fihrIA text + VAD interval + Whisper word
timing; weak alignment falls back to the whole VAD interval with
`uncertainty=high` — word times are never invented), a story-state
ledger validator (events need timestamped evidence; causation needs its
own evidence), and budgeted selective overlap-rescue triggers.

Pinned engine identities live in `language_bridge.ENGINE_PINS` and the
`darija_asr` section of `config.example.json`: fihrIA-ASR 0.6B GGUF
(`fihriaLab/fihrIA-ASR-0.6B-GGUF` rev `92142025…`, Apache-2.0, Q4_K_M +
BF16 mmproj, SHA-256 pinned) on llama.cpp ≥ build 9199 (MIT,
localhost-only, zero-network), Silero VAD v6.2.3 ONNX (MIT) as the
segmentation/hallucination gate, Whisper Turbo via `asr.py` for
EN/FR/MSA + word timing/uncertainty. Weights/runtimes are never bundled;
acquiring them needs owner approval and hash verification.

Evidence scope (2026-12-24 validation, independent review PARTIAL):
synthetic EP-001 gold only (51 words) fihrIA WER 17.6% vs forced-`ar`
turbo 31.4%; better keyword retention on silver ep6; empty output on
noise/silence probes; Latin-script code-switch. Not established:
real-Darija WER, caption readiness (no word timestamps/confidence —
caption pipeline unchanged), livestream/gaming/overlap readiness, or
superiority over glossary-prompt turbo. Unknown-language audio can be
labelled "Darija" with fluent nonsense, so an external language gate
(routing above) is mandatory. Thresholds are starting points to tune on
held-out authorised material.

### `captions.py` — caption JSON → ASS (RTL via libass)

```bash
python3 captions.py captions.json out.ass [--font "Noto Sans Arabic"] [--width 1920 --height 1080]
```

Input `[{start, end, text, style?}]` in output-timeline seconds;
styles `Cap` (bottom) and `Hook` (top). Fonts/sizes/margins via flags/config.

### `design.py` — editorial slides (Pillow/libraqm)

```bash
python3 design.py slides.json [--config config.json] [--out-dir out/]
```

`slides.json`: `{"slides": [{file, kicker?, title, lines[], chips[], accent,
footer?, footer_l?}]}`. Canvas, direction/language, fonts and footers are
config (defaults: 1280×720 RTL Arabic). Accents: green/amber/red/blue/purple.

### `merge_score.py` — discovery merge + scoring

```bash
python3 merge_score.py --base-dir discovery/ --out-dir discovery/out/
```

Reads `consolidated-channels.tsv`, `moroccan-mena.tsv`, `western.tsv`,
`asian.tsv` and `inputs/{resolved.tsv, channel_subs.tsv,
web-resolutions.json, SCORED-60.template.md}` from `--base-dir`; writes
`merged-channels.tsv` + `SCORED-60.md` to `--out-dir`; prints one JSON
summary. **Input data files are not bundled** (research data stays outside
Git). The `OVERRIDE`/`MANDATORY` tables encode one dated discovery round's
editorial judgement for specific public channels — review before reuse.

## Agent invocation examples

```bash
# 1. Catalogue evidence for a channel you already pulled with yt-dlp
python3 smi.py catalogue pull/videos-flat.json --reference "$(date -u +%FT%T)" > evidence/catalogue.json

# 2. Video forensics before writing any interpretation
python3 smi.py video work/clip.mp4 > evidence/video.json
python3 qa_runner.py work/clip.mp4 --cuts 0,4.05 > evidence/qa.json

# 3. Selective Darija ASR on a candidate window only
python3 asr.py --config config.json --model-dir "$WHISPER_MODEL" \
  --out work/transcript.json work/window.wav

# 4. Captions + slides for an original/licensed production
python3 captions.py work/captions.json work/captions.ass
python3 design.py work/slides.json --config config.json --out-dir work/slides/
```

Interpretation (hooks, structure, comment themes, editorial selection) is the
calling agent's layer: cite the envelope, label FACT/INFERENCE/HYPOTHESIS/GAP,
never rewrite measurements.

## Tests

```bash
python3 -m unittest discover -s tests
```

Stdlib only; ffmpeg tests generate their own media and skip gracefully when
ffmpeg/ffprobe are absent. No network, no fixtures, no model weights.

### Opt-in regional audiovisual diagnostics (experimental)

Existing no-option QA behavior is unchanged. These opt-in checks require only
the already optional NumPy dependency and local FFmpeg/ffprobe, with source
hashes and timing evidence. They are diagnostics for independent review, **not**
native listening, word/phoneme alignment, semantic video perception,
cinematography/acting or publication approval.

```sh
# Standard legacy QA remains a separate command.
python3 qa_runner.py /path/to/local.mp4
# For bounded regional analysis without legacy global frame caching/scans:
python3 qa_runner.py /path/to/local.mp4 --regions-only \
  --temporal-regions temporal-regions.json --audio-regions audio-regions.json
```

- [Temporal regions](TEMPORAL-REGIONS.md), [example](temporal-regions.example.json):
  native ROI and actual presentation timestamp coverage, regional shift and
  residual/area continuity, shot-cut reset, expected blink/hold annotation.
  Manually/projected registered regions required; choose shot-specific regions.
- [Audio regions](AUDIO-REGIONS.md), [example](audio-regions.example.json):
  verify expected reference files by exact SHA-256, measure waveform match and
  placement; low/ambiguous correlation yields no claimed offset. Optional
  per-shot fixed native mouth ROI and concurrent audio energy correlation
  are **coarse** timing proxies, not phonemes or voice identity. Reference
  paths must be authorized local files within the input media directory.
- `--regions-only` is required when either regional option is selected. It explicitly skips default global motion, black/freeze/loudnorm
  scans and baseline comparison, and does not force a whole file frame count.
  Its output says `regional_diagnostics_only`. Run default QA separately
  when required; review actual full scene, voices, mixing and context.
- The modules reject unsupported or incomplete coverage rather than invent
  frames/lag. Return status/measurement availability and independent-review
  limits, not weighted artistic ratings. Long VOD sources require authorized
  local bounded chapters/candidate excerpts; retain original source timecodes. Temporal windows and cuts are absolute
  presentation timestamps; audio windows are media-origin-relative. Normalize
  explicitly for nonzero origins. ROI coordinates are coded pixels, not rotated display coordinates.
- Media is local only, no new providers or paid calls. Do not install large
  models on the strength of the examples; any future native AV model pilot
  must be separately qualified, with privacy/cost approval as applicable.
