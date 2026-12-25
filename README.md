# media-studio-software (private)

Independently owned software for shared media intelligence, clipping and
creative-studio production. Any authorised agent (Muse, Rally, future agents)
or a human in a plain terminal can operate these tools: standard CLI,
structured JSON in/out, documented interfaces, no platform dependency in
core code.

## Packages

- `packages/media_intelligence/` — deterministic media analysis: catalogue
  statistics, video forensics (cuts/silence/freeze/loudness), comment
  coverage, scene extraction, ASR + RTL captions, shared QA. Evidence
  envelope `smi/1`: measurements with provenance/confidence/limitations;
  interpretation is a separate LLM layer, never baked into measurements.
- `packages/clipping/` — moment-selection and clip-QA primitives, hybrid
  long-form prefilter, editorial prompts. Source audio/voices/reactions are
  preserved; no generated dialogue or synthetic substitution.
- `packages/channel_profiles/` — versioned channel-profile contract
  (`channel-profile/1`) + validator; channel/customer configuration
  separated from shared engine logic.
- `packages/creative_studio/` — studio kernel (capability registries,
  contracts, drift verification), documentary-graphics production template,
  reusable production prompts and character specifications.
- `packages/voice/` — provider-neutral character voice synthesis:
  ElevenLabs (`eleven_v4`) and Fish Audio (`s3-pro`, free route is
  non-commercial evaluation only) adapters behind one protocol,
  character voice catalogue + timing/lip-sync cue contracts.
  Credential-free request plans, offline tests, placeholders only.
- `packages/houma/` — Houma (الحومة) own-code production: layered-raster
  renderer v2, 217-part character-asset pipeline, clean-plate environments,
  EP2/EP3 episode builders (development milestones, not publishable),
  branding config (proposed) and genuine-2.5D/parallax experiments.
  Media lives in Dropbox D18 bundles, never git; see package README.

`tools/` holds repo utilities (secret scanner). `prompts/` holds versioned
agent workflows. Knowledge/research/decisions live in Obsidian; private
assets/backups in Dropbox; this repo is software only.

## Quick start

Requirements: Python 3.12 (stdlib core), ffmpeg/ffprobe for media analysis
(scene extraction also needs yt-dlp, node and zip).
Optional pinned dependencies per package (`requirements.lock.txt`) enable
ASR/caption rendering; nothing is installed automatically.

```bash
make test            # all package test suites, stdlib only
make scan-secrets    # pre-commit secret/PII scan over tracked files
```

Each package README documents install, CLI usage, JSON contracts and agent
invocation examples.

Honest capability status: `docs/CAPABILITY-INVENTORY.md`.

## Boundaries

- No credentials, operational databases, third-party media, model
  weights, binaries or PII in this repo — ever. Sanitised example
  registries/benchmarks and dated editorial scoring tables ship as
  production configuration; private research and strategy stay in Obsidian.
- External tools (yt-dlp, ffmpeg, faster-whisper, Blender) are documented
  pinned dependencies, never vendored. See `THIRD_PARTY_NOTICES.md`.
- YouTube Data API access lives in the companion
  `global-intelligence-engine` repo (portable adapter, env-var credential,
  quota + retention policy) and is consumed via its documented interface,
  not copied here.
- Provenance of every extracted file: `docs/provenance.md` plus per-package
  `PROVENANCE.md`.

## Licence

Proprietary, all rights reserved. See `LICENSE`.
