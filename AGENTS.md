# Agent instructions — media-studio-software

Any authorised agent may operate this repo. Muse and Rally are operators,
not owners; nothing here may depend on a specific agent platform.

## Rules

- Read the package README before invoking a tool. Prefer the documented
  CLI/JSON interface over importing internals.
- Deterministic tools return measurements with provenance, confidence and
  limitations. Interpretation is your layer: label it as interpretation,
  never rewrite measurements.
- Never commit credentials, operational data, third-party media, model
  weights, binaries or PII. Run `make test` and `make scan-secrets` before
  committing; commit only allowlisted files, never a workspace dump.
- Reuse before building: check `packages/` and documented external tools
  (yt-dlp, ffmpeg, faster-whisper) before writing a new primitive. Dedupe
  into the shared package instead of copying per project.
- Knowledge, research and creative decisions belong in Obsidian; private
  assets/backups in Dropbox. Executable workflows, prompts, schemas and
  production configs belong here.
- Rights status defaults to `unknown-no-use`. Produce/publish only from
  original, licensed or authorised material, with owner approval gates
  respected.
- Keep interfaces portable: stdlib-first Python, standard env vars for
  credentials, config templates with placeholders only, pinned optional
  dependencies, tests that run in a clean environment.
