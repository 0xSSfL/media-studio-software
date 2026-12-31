# Install

Core requirement: Python 3.12, standard library only. Media analysis also
needs `ffmpeg`/`ffprobe` on PATH. Nothing installs automatically and no
account or credential is required for the test suites.

```bash
git clone <private-remote> media-studio-software
cd media-studio-software
make test
```

Optional capabilities use pinned dependencies per package. Create an
isolated environment per package and install only what you need:

```bash
python3 -m venv .venv
.venv/bin/pip install -r packages/media_intelligence/requirements.lock.txt
```

External binaries (yt-dlp, Blender, Bob) are documented pinned downloads in
the package READMEs and are never committed. Model weights (Whisper) are
downloaded by the operator into a local cache outside Git.

Credentials, when a tool needs them, come from standard environment
variables documented per package. Copy `config.example.json` templates to
`config.json` (gitignored) and fill placeholders locally.

## Phase 1 portable CLI (report-only default)
```sh
python tools/studio.py doctor
python tools/studio.py profiles
python tools/studio.py plan clipping
python tools/studio.py install core --apply   # explicit mutation only
python tools/studio.py rollback core
python -m unittest tools.test_studio
```
Profiles: core, clipping, transcription, voice, animation, intelligence, full
(union, isolated venvs, exact existing pins, no upgrades). Windows/GPU:
supported by design, unverified until real CI/host test. fihrIA/Whisper model
acquisition BLOCKED pending approved revision hashes/licences; Vox pins in
docs/voxcpm2-local.md, Linux original-fiction guard preserved. Local config
template: tools/config.example.json (copy outside repo, no IDs/secrets in Git).

> Phase 1 scope: read-only doctor/profiles/plan + manifest verify. Install/rollback/restore disabled until separately validated. Windows execution unverified.
