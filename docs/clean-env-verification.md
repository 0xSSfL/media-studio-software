# Clean-environment verification — 2026-12-24

Fresh clone to a temp directory, empty environment
(`env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=/tmp/mss-home`), Python
3.12 stdlib + system ffmpeg only. No Muse tools, no credentials, no
network, no installs.

## Tests

```text
make test
== packages/media_intelligence   Ran 20 tests  OK
== packages/clipping             Ran 66 tests  OK
== packages/creative_studio      Ran 29 tests  OK
```

115 tests total, all passing. This includes the studio kernel drift tests
that previously failed on 61 external registry paths: registries now ship
sanitised as examples (package-relative shipped paths verified, external
paths placeholder + `exists: null`, never drift until a live copy declares
them).

## Real invocations (JSON output)

- Media intelligence: `smi.py catalogue` over a synthetic 3-video catalogue
  returned the `smi/1` envelope with provenance SHA-256, confidence and
  limitations.
- Clipping: `hybrid.py --signals` over synthetic 120 s audio/motion/cut
  signals returned arms JSON (transcript arm honestly `skipped` without
  segments, multimodal picks scored).
- Creative studio: `studio_v1.py verify` checked 75 registry entries,
  drift 0, 70 unverified external placeholders; production template
  `--validate-only` on the demo scene: `VALID … 5 scenes, 21.0s`.

## Security scan

```text
python3 tools/scan_secrets.py
scanned 77 tracked files, 10 patterns, hits=0 (scanner since hardened:
worktree scan, 11 patterns; rerun before push)
```

Not verified live (documented gaps): faster-whisper ASR end-to-end and
yt-dlp network pull (no installs/network in this proof); rendering paths
that need Pillow/ffmpeg beyond validate-only.
