# Backup and recovery

- Source of truth for software: this private Git repository. Clone the selected immutable commit, use the appropriate local Python environment (see [install](install.md)), and run focused offline package tests. Core tests need no platform account; optional dependencies/assets can cause skipped tests. A test pass is not an editable replay.
- Knowledge/decisions: Obsidian AI Workspace (canonical). Private assets,
  media, editable dependency bundles and production evidence: [Google Drive Studio](https://drive.google.com/drive/folders/1O83_9SaR2HfSFTP5c9_mM9LNNLaRF8Qo). Current Obsidian notes are synced to [the Google Drive vault](https://drive.google.com/drive/folders/1SWWv84zk2m36kFKbI8KON4PlBD0s9pUQ). Do not write to the old Dropbox location. Restore from authorized Drive archives and exact hashes, never from reconstructed assumptions. Start with [the shared asset reference index](https://drive.google.com/file/d/1m8B4pVCIVqWFOaNQxXVY0c9zY_Lt7B4J/view) and the selected production manifest. A missing external dependency blocks its replay.
- External binaries and models are re-downloaded at the pinned versions in
  package READMEs/`requirements.lock.txt`; verify hashes where recorded.
- Credentials are re-issued by the owner at each provider and injected via
  environment variables. A lost credential is rotated, never recovered
  from Git history.
- If a package test fails after restore, check Python version (3.12),
  ffmpeg presence, and that example registries/configs were copied to
  their live names where a package README requires it.
