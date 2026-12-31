# Backup and recovery

- Source of truth for software: this Git repository (private remote once
  approved). Clone anywhere, `make test`, done — no platform account is
  required to run the core tools.
- Knowledge/decisions: Obsidian AI Workspace (canonical). Private assets,
  media and backups: Dropbox. Operational data is never in Git and must be
  restored from Dropbox snapshots, not reconstructed from this repo.
- External binaries and models are re-downloaded at the pinned versions in
  package READMEs/`requirements.lock.txt`; verify hashes where recorded.
- Credentials are re-issued by the owner at each provider and injected via
  environment variables. A lost credential is rotated, never recovered
  from Git history.
- If a package test fails after restore, check Python version (3.12),
  ffmpeg presence, and that example registries/configs were copied to
  their live names where a package README requires it.

## Phase 1 recovery CLI
Assets truth is Google Drive Studio (Dropbox note above is stale). Verify and
restore exact manifests (hash/size, safe relative paths, traversal/symlink/
partial/overwrite rejected, staging + atomic rename, originals kept):
```sh
python tools/studio.py verify manifest.json /path/to/source
python tools/studio.py restore manifest.json /path/to/source /path/to/new-workspace
```
