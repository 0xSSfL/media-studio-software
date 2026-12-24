# Security and privacy boundaries

- Credentials come only from environment variables or an operator-chosen
  credential provider. Never commit keys, tokens, `.env` files, cookies or
  voice/account identifiers.
- Run `make scan-secrets` before every commit. It scans tracked files for
  secret patterns, absolute home paths and email addresses and reports
  file + pattern only, never values.
- Operational data (databases, live configs, reports, downloaded media,
  transcripts of third-party content, PII) stays outside Git: Obsidian for
  knowledge, Dropbox for private assets/backups. Sanitised example
  registries and dated editorial tables are production configuration and
  must be reviewed before each push.
- Platform data follows the owning adapter's retention policy (YouTube:
  non-authorized data at most 30 days, derived metrics restricted). Do not
  copy platform payloads into this repo as fixtures without a provenance
  and licence note.
- Rights: clipping/production tools operate on original, licensed or
  authorised material only. Rights status is recorded in tool output
  (`unknown-no-use` by default) and must not be silently upgraded.
- Report a leaked credential to the owner immediately and rotate it at the
  provider; history rewriting alone is not remediation.
