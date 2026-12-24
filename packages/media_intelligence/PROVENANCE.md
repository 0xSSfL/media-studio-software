# PROVENANCE — packages/media_intelligence

Extraction date: 2026-12-24. Owner-approved consolidation into Repo B
`media-studio-software` (staging; no remote/push at extraction time).
Copy-in only: every original below remains untouched in place.
All files are the owner's own code (no third-party source vendored);
repository licence is the owner's decision at push time. External tools
(ffmpeg LGPL/GPL build-dependent, yt-dlp Unlicense, faster-whisper MIT,
Pillow HPND, numpy BSD) are invoked/installed, never bundled.

| Package file | Source (workspace-relative) | Licence | Changes made at extraction |
|---|---|---|---|
| `smi.py` | `projects/software-foundation/staging/smi.py` | own code | Docstring de-referenced from internal investigation paths; ffmpeg/ffprobe overridable via `SMI_FFMPEG`/`SMI_FFPROBE` with a JSON error when missing. Logic/envelope unchanged. |
| `tests/test_smi.py` | `projects/software-foundation/staging/test_smi.py` | own code | Converted script asserts to `unittest` classes (catalogue/comments/video); ffmpeg video test skips when ffmpeg/ffprobe absent. Same generated-media method and assertions. |
| `qa_runner.py` | `projects/media-studio/shared-assets/qa/qa_runner.py` | own code | numpy import optional (motion metrics degrade to a JSON `error` field; probe/black/freeze/loudnorm run stdlib+ffmpeg); `--fps` flag (was hardcoded 30 in segment math); empty-frame/empty-segment guards; `main(argv)` + exit code; ffmpeg/ffprobe env overrides (`QA_FFMPEG`/`QA_FFPROBE`). Metrics unchanged. |
| `extract-scenes.sh` | `tools/extract-scenes.sh` | own code | `--help` + argument guard (exit 2 + usage); yt-dlp resolved from `YT_DLP` env / PATH / standalone file run via python3 (binary NOT committed; pinned 2026.12.12 documented in README); `SCENE_THRESHOLD`/`MAX_HEIGHT` env parameters; dependency + report-existence checks; zero-scene guard (contact sheet skipped, count via `find`); final stdout is one JSON object instead of `scenes=N zip=...`. Download/scene/tile/zip behaviour otherwise unchanged. |
| `asr.py` | `projects/viral-clipping/execution/production-2026-12-23/src/asr.py` | own code | Hardcoded `language="ar"` + Darija initial prompt parameterised: default auto-detect/no prompt, `--preset darija` reproduces original settings, `--language`/`--initial-prompt`/`--config` override; positional args → argparse (`--model-dir`, `--out`, files); device/compute-type/beam/threads parameterised (`ASR_THREADS`/`ASR_BEAM` env kept); faster-whisper + numpy imports lazy so module imports/tests pass without them; stdlib WAV fallback; progress to stderr, one JSON summary to stdout. Segment/word output schema unchanged. |
| `captions.py` | `projects/viral-clipping/execution/production-2026-12-23/src/captions.py` | own code | ASS header parameterised (resolution, fonts, sizes, margins, colours, outline/shadow) via `build_ass(rows, cfg)`, CLI flags and `--config`; defaults byte-equivalent to the original 1280×720 Arabic design; argparse CLI; JSON stdout summary. |
| `design.py` | `projects/viral-clipping/execution/production-2026-12-23/src/design.py` | own code | Pillow import lazy (module imports/tests pass without it); hardcoded font file paths → config candidates with first-existing resolution + explicit overrides; hardcoded episode footer/licence footer → config/per-slide parameters, default empty; canvas size, direction and shaping language parameterised (LTR layout mirrored); `--out-dir`; JSON stdout summary. Rendering design unchanged for default RTL config. |
| `merge_score.py` | `projects/agent-hq-research/global-creative-studio/discovery/merge_score.py` (located on disk, 455 LOC) | own code | `--base-dir`/`--out-dir`/`--date` arguments (was: inputs/outputs beside the script, hardcoded round date); stdout is now a single JSON summary object (was JSON + human lines; the Giro-specific print/crash-if-absent removed); docstring rewritten to document required inputs. Merge/scoring/selection logic, OVERRIDE/MANDATORY editorial tables and label rules unchanged — tables encode the 2026-12-23 round's judgement on specific public channels and are flagged in README/docstring for review before reuse. |
| `config.example.json` | new (extraction) | own | Template for `asr`/`captions`/`design` sections; placeholder values only, no credentials. |
| `requirements.lock.txt` | `projects/viral-clipping/execution/gate1-diy/requirements.lock.txt` (subset) | pins only | Relevant subset (faster-whisper stack + numpy); opencv excluded (unused here); Pillow pinned to locally verified 10.2.0 (was not in source lockfile) and noted as such; stdlib-core statement added. |
| `tests/test_captions_asr_design.py`, `tests/test_qa_extract_merge.py` | new (extraction) | own code | Stdlib unittest coverage for the parameterised surfaces: caption ASS build/CLI, ASR preset/config resolution + stdlib WAV load + import-without-deps, design wrap/font resolution, qa_runner JSON on generated clip, extract-scenes help/arg-guard/syntax, merge_score help + synthetic-dataset round. |
| `language_bridge.py`, `tests/test_language_bridge.py` | `projects/viral-clipping/execution/discovery-2026-12-24/production-execution/software/` (proposal, 18 tests) | own code | Integrated 2026-12-24 (sync audit Lane B): schema renamed `language-bridge/1`; pinned engine identities added as `ENGINE_PINS` data + `darija_asr` config section (fihrIA-ASR 0.6B GGUF Apache-2.0 rev `92142025…`, Silero VAD v6.2.3 MIT, llama.cpp ≥9199 MIT — identities/hashes only, no weights/runtime vendored); 5 fixture-adapter/pin tests added (23 total, mocked inference). Routing/bridge/ledger/rescue logic unchanged. |
| `README.md`, `PROVENANCE.md` | new (extraction) | own | Install/CLI/envelope/agent-invocation docs; this fragment. |

## Exclusions (deliberately not copied)

- yt-dlp binary (3.1 MB standalone) — pinned download documented instead.
- Whisper/CTranslate2 model weights, venvs, wheels — model dir is a parameter.
- merge_score input/output data (`*.tsv`, `inputs/*`, `SCORED-60.md`) —
  research data; only the code was extracted, tests use synthetic data.
- Production episode assets/configs beside the ASR/caption/design sources
  (build scripts, editorial content, thumbnails, media) — not shared tools.
- Any secrets, credentials, PII, voice IDs, third-party media: none present
  in sources; verified by grep at extraction (see package test/report).
- No absolute home-directory paths in extracted code (font defaults are
  system `/usr/share/fonts/...` candidates, overridable in config).
