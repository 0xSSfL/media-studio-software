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
