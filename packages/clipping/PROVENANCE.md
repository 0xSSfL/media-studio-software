# Provenance — packages/clipping

Fragment for the repo-level provenance/third-party record. Extracted
2026-12-24 under the owner-approved software-foundation consolidation
(Repo B `media-studio-software`). Copy-in only: originals remain in the
viral-clipping project, untouched. Source paths below are relative to that
project (`projects/viral-clipping/` in the owner workspace).

## Included

| File here | Source | Licence | Changes |
|---|---|---|---|
| `src/clipmint_components.py` (608 lines) | `execution/clipmint-revisit/prototype/clipmint_components.py` | Own code. Clean-room reimplementation of separable logic concepts from Clipmint (MIT, © 2026 Bennett Church / BencStudio, commit `84dc0c0` mapped in the source project's clipmint-revisit report). No Clipmint code copied verbatim; attribution kept in the file header. The Clipmint app itself is **not** vendored. | None — verbatim copy. |
| `tests/test_clipmint_components.py` | `execution/clipmint-revisit/prototype/test_clipmint_components.py` (58 tests) | Own code | Import path adapted (`src/` on `sys.path`); run instruction updated to `python3 -m unittest discover -s tests`. Test bodies unchanged. |
| `src/hybrid.py` | `execution/hybrid/src/hybrid.py` (179 lines) | Own code | **Refactored, not verbatim.** The source was a top-level benchmark script (hardcoded workspace ROOT, SAMPLE pseudo-episode build from stock/TTS assets, rendering, QA sheet). Extracted only the reusable scoring core — `windows`, `mm_score`, `sem_score`, `pick`, `iou`, arms A/B/C — preserving original weights/formulas; paths/keywords/windows became arguments/config; numpy/Pillow replaced with stdlib (`wave`/`array`/`math`) so tests run stdlib-only; added `extract_signals` (ffmpeg/ffprobe paths configurable), JSON CLI, and explicit labelling when segments are absent. SAMPLE chapter content, overlay/ASS rendering and QA-sheet code dropped. |
| `tests/test_hybrid.py` | New, written for this extraction | Own code | Covers windows/pick/iou, score bounds, arm comparison with/without segments, CLI `--signals` JSON round-trip. |
| `prompts/moment-selection-rubric.md` | `execution/clipping-re2/ai-editorial/RUBRIC.md` (v0.1, 2026-12-23) | Own operational prompt/rubric | Verbatim + provenance header. |
| `prompts/editing-playbook.md` | `execution/real-clipping/editing-research/EDITING-PLAYBOOK.md` (2026-12-23, PROPOSED for production use) | Own operational playbook | Sections 1–9 verbatim + provenance header; §10 evidence table and Obsidian summary omitted (research record, third-party metrics). |
| `requirements.lock.txt` | `execution/gate1-diy/requirements.lock.txt` | Pinned third-party packages (own licences) | Subset only: optional faster-whisper ASR stack lines copied verbatim with pins unchanged; header added. Core needs no third-party packages. |
| `config.example.json`, `README.md`, this file | New | Own | Placeholders only; no episode/source config. |

## Excluded (deliberately)

- `execution/hybrid/src/real_hybrid.py` — **excluded prototype.** Top-level
  script bound to one specific source file, ASR venv/model paths and a
  split-screen render layout; not cleanly de-hardcodable beyond the hybrid
  core already extracted. Its distinct signal ideas (zero-crossing
  laughter proxy, speech-density term) are a documented future variant,
  not carried over. Same for sibling benchmark scripts
  (`bc_benchmark.py`, `r1_bc.py`, `rerender.py`).
- Third-party clones: Clipmint app, AutoClip (both copies) — never vendor;
  dependency/reference only if revived, pinned upstream.
- PII/commercial: `execution/commercial/prospects.csv` (prospect emails/
  contact routes) and outreach drafts — parked direction, kept out.
- Media/assets: all source videos, derived clips, stock SAMPLE assets,
  frames/contact sheets, ASR model weights, venv/wheels, checkpoint ZIPs.
  Rights registry entries (URL + licence + hash) belong in research
  records, media in private asset storage — not in this package.
- Research reports, benchmark CSVs, discovery scrapers, SAMPLE proof-packs,
  reconstruction renders, vault snapshots (`integration/`) — evidence
  archive, not software.
- No secrets, credentials, API keys or absolute workspace paths are
  included (grep-verified at extraction; see package QA notes in the
  consolidation report).

## Verification at extraction

- `python3 -m unittest discover -s tests` from the package root:
  component suite (58 tests) + hybrid suite, stdlib-only.
- Grep for absolute home paths / secret patterns / PII: clean.
- No file over 5 MB; no media files.
