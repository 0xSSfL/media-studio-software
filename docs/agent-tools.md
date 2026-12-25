# Agent tool index

Every tool is callable from a plain terminal; analysis tools print
structured JSON (the production-template validator prints a text verdict).
Exact flags live in each package README; this index is the routing map.

## Channel / video / audience intelligence — packages/media_intelligence

- Catalogue statistics and outlier scoring over exported video metadata.
- Video forensics: cuts, silence, freeze, loudness with `smi/1` evidence
  envelope (provenance, confidence, limitations, rights status).
- Public comment coverage analysis over exported comment data.
- Scene extraction for reverse engineering (yt-dlp + ffmpeg).
- ASR transcription (optional faster-whisper) and RTL caption generation.
- Shared media QA (loudness/freeze/black detection).

YouTube Data API retrieval itself is owned by the companion
`global-intelligence-engine` adapter; feed its JSON output into these
tools instead of re-fetching.

## Moment selection / clipping — packages/clipping

- Highlight candidate scoring and clip QA primitives.
- Hybrid long-form prefilter combining audio/visual signals before any
  transcription.
- Editorial prompts for moment selection and clip review.

## Production — packages/creative_studio

- Studio kernel: capability registries, contracts, drift verification.
- Documentary-graphics production template with scene schema validation.
- Reusable production prompts and character specifications.

## Houma production — packages/houma

- `python3 packages/houma/cli.py validate-scene|validate-contract|validate-receipt <file.json>` — Dot contract validation, JSON envelope.
- `python3 packages/houma/cli.py gate|package <master.mp4> --format H|V --fps 24 --expected-frames N --audio silent-slot` — ffprobe packaging gate; FAIL packages nothing.
- Dot production (`packages/houma/dot/`, media via `HOUMA_ASSETS`, Blender via `BLENDER_BIN`): `cli.py proof --out-dir DIR [--seconds 4 --workers 4]` native H+V proof, labelled substitute plate + silent slot, shard-receipt resume; `thumbnail|insert --substitute|--plate P`; `plates [--textures-only]`; `audio-timing <stem...>` (hash-keyed, silent never publishable); `join`, `verify-native`.
- Voice-first graphic aperture: `packages/voice/voice_dynamics.py` (offline, exact stem SHA, measured RMS, not alignment); `packages/houma/dot/insert_contact.py` connects macro hands to matching forearms. Read the voice-first and editorial cover guidance in `packages/houma/docs/DIRECTOR-CONTRACT.md`.
- Capability catalogue + honest blocked list: `packages/houma/DOT-INTEGRATION.md`; module map/provenance: `packages/houma/dot/README.md`.

## Interpretation layer

Deterministic output carries `interpretation: null`. Agents fill that
layer from versioned prompts in `prompts/` and package prompt folders,
labelling conclusions as interpretation with evidence links.
