# N Income Studio — Media Studio Software

Private, owner-controlled toolkit for producing and reviewing original cartoons, editorial clips and media intelligence. It is a **production studio**, not a single animation engine: portable Python tools, explicit contracts, reusable actions and reproducible scene packages. Agent providers are replaceable.

## Start here

- [Documentation index](docs/README.md)
- [Studio workflow and quality gates](docs/STUDIO-PRODUCTION.md)
- [Houma EP01 — current production](packages/houma/ep01-2026-12-29/README.md): **The Invitation, Director R1c** is the owner-selected S01–S06 foundation. S07–S08 are separate review work, not approved or published.
- [Private Drive production index](https://drive.google.com/file/d/1QvsEWOfPIwD8Gt0U7sB-OCIDDntrl_gf/view) — current videos, editable source and recovery links.

## What lives here

| Area | Purpose | Entry point |
| --- | --- | --- |
| Houma | Cartoon renderer, character/plate tooling, movement, staging, editable scene revisions and QA | [Houma](packages/houma/README.md) |
| Creative Studio | Capability registries, contracts, format packs and documentary graphics | [Creative Studio](packages/creative_studio/README.md) |
| Clipping | Candidate selection, source/output quality gate, repeatable edits, opt-in live watcher and ASR routing | [Clipping](packages/clipping/README.md) |
| Media intelligence | Catalogue analysis, forensic QA, AV regional diagnostics, language and caption tools | [Media intelligence](packages/media_intelligence/README.md) |
| Voice | Provider-neutral voice catalogue, approved pronunciation, timing, cache and selective generation | [Voice](packages/voice/README.md) |
| Channel profiles | Versioned channel-specific configuration and validator | [Channel profiles](packages/channel_profiles/README.md) |
| Capabilities lab | Preserved optimization source, benchmark runners, reusable proofs and historical 3D experiments; opt-in only | [Capabilities](capabilities/README.md) |

## Quick start

Python 3.12, FFmpeg/ffprobe, and package-specific optional dependencies. See [install](docs/install.md) and [recovery](docs/recovery.md). Use an authorized private checkout and the appropriate private asset pack; do not download or generate material just to run tests.

```bash
make test
make test-capabilities  # optional offline optimization tests (NumPy where required)
make scan-secrets
```

Use `PY=/path/to/venv/bin/python` or an existing `HOUMA_ASSETS` directory if required by the relevant test or replay. Tests and technical measurements are evidence, not an artistic approval or live-platform certification.

## Sources of truth

- **GitHub:** executable source, versioned configuration/templates, tests, scripts, reusable optimizations and sanitized evidence. Work through a reviewed PR, not direct pushes to main.
- **Google Drive:** private video masters, binary assets, editable dependency packs, sound and QA artifacts; exact IDs and hashes in the scene index and source README. See [Studio Houma](https://drive.google.com/drive/folders/10kBKDEImWu9GmLaDZwwu23bcILxqxFyb).
- **Obsidian on Google Drive:** canonical owner decisions, knowledge and production lessons. [Current vault folder](https://drive.google.com/drive/folders/1SWWv84zk2m36kFKbI8KON4PlBD0s9pUQ). Do not write to the old Dropbox location.
- **Rally:** operational coordination and handoffs. Published content and accounts remain owner-controlled.

## Engineering and rights boundaries

No credentials, private operational records, model weights, binary art/video, third-party media or unlicensed source in Git. Preserve provenance, keep dependencies optional, record approval and rights separately, and do not activate a watcher, spend money or publish merely by merging code. [Agent tools](docs/agent-tools.md), [licensing](docs/LICENSING-COMMERCIALIZATION.md), [third-party notices](THIRD_PARTY_NOTICES.md), [security](SECURITY.md).

Proprietary, all rights reserved. See [LICENSE](LICENSE).
