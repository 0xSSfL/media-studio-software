# Provenance manifest

Copy-in extraction 2026-12-24 from the owner's production workspaces.
Originals remain in place and production continues there; this repo is the
consolidated software home. Per-file source path, licence, changes and
exclusions are recorded in each package `PROVENANCE.md`:

- `packages/media_intelligence/PROVENANCE.md` — SMI envelope CLI, shared
  QA runner, scene extraction, ASR/RTL captions/design, catalogue
  merge-score. Excluded: yt-dlp binary, Whisper models, research TSV
  inputs, episode configs.
- `packages/clipping/PROVENANCE.md` — clipmint components (clean-room,
  Clipmint MIT attribution), hybrid prefilter core, editorial rubric and
  editing playbook. Excluded: Clipmint/AutoClip clones, PII prospect data,
  media, SAMPLE proof packs, prototype benchmark scripts.
- `packages/creative_studio/PROVENANCE.md` — studio kernel, contracts,
  sanitised example registries (external paths as placeholders, voice IDs
  and credit counts scrubbed), production template, Yusuf cast config and
  character spec. Excluded: episode assets/media, experiment trees,
  third-party clones and binaries.

- `packages/houma/PROVENANCE.md` — Houma renderer/assets/environments/
  production/experiment code (2026-12-24). Excluded: restricted external
  2.5D skill code, reference media, all artwork/renders/voice stems
  (Dropbox D18 bundles).

Root files (README, AGENTS, SECURITY, Makefile, scanner, docs, prompts)
were authored for this repo; `tools/scan_secrets.py` is adapted from the
companion `global-intelligence-engine` scanner with added Google-key,
absolute-path and email patterns.

Hard caps honoured: no file over 5 MB, total under 25 MB. No credentials,
operational databases, private research, third-party media, model weights
or PII are included.
