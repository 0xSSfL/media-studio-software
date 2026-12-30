# Install

Core requirement: Python 3.12, standard library only. Media analysis also
needs `ffmpeg`/`ffprobe` on PATH. Nothing installs automatically and no
account or credential is required for offline tests. Optional dependency and asset-gated cases may be skipped; report those separately.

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

`make test PY=/absolute/path/to/venv/bin/python` passes a single interpreter to every package; it does not satisfy incompatible package pins simultaneously. Run package-specific environments where needed, e.g. `cd packages/creative_studio && /absolute/path/to/venv/bin/python -m unittest discover -s tests`. Record actual interpreter/dependency versions, skipped tests and exact source revision. The [R1c replay](../packages/houma/ep01-2026-12-29/director-R1c/README.md) has its own declared environment and private input hashes. Do not substitute historical package pins or claim a full clean replay from unit tests.

External binaries (yt-dlp, Blender, Bob) are documented pinned downloads in
the package READMEs and are never committed. Model weights (Whisper) are
downloaded by the operator into a local cache outside Git.

Credentials, when a tool needs them, come from standard environment
variables documented per package. Copy `config.example.json` templates to
`config.json` (gitignored) and fill placeholders locally.
