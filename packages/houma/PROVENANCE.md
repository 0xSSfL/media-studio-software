# Provenance — packages/houma

Copy-in extraction 2026-12-24 (Knowledge Audit Closure, Lane A) from the
owner's production workspaces. Originals remain in place; this package is
the consolidated software home. All code below is own work written for
Houma (proprietary, repo `LICENSE`); no third-party code is included.

## Source map (workspace path -> package path)

Source root: `workspace/projects/agent-hq-research/content-production/`

| Source | Package |
|---|---|
| `houma-excellence/production/{renderer,episode,lines,audio_synth,extras,make_voices}.py`, `README.md`, `ECONOMICS.md`, `SELF-CHECK.md`, `voice/timing.json`, `out/{ep2,phasec}.srt` | `production/` (same names) |
| `houma-excellence/repeatability/{ep3.py,README.md,SCRIPT-EP3.md,ECONOMICS.md}`, `voice/timing.json`, `out/ep3.srt` | `repeatability/` |
| `houma-excellence/assets-v2/{build_assets_v2.py,make_validation.py,manifest.json,README.md}` | `assets-v2/` |
| `houma-excellence/environments/{build_plates.py,manifest.json,README.md}` | `environments/` |
| `houma-excellence/branding/{build_branding.py,brand-tokens.json,channel-profile.houma.proposed.json,IDENTITY.md,EP2-THUMBNAILS-TITLES.md,ECONOMICS.md,README.md,SOFTWARE-INTEGRATION.md,economics-template.csv}` | `branding/` |
| `houma-excellence/story/{SCRIPT-EP2.md,PREMISES.md}` | `story/` |
| `houma-excellence/{BIBLE.md,AUDIT.md,DEFECT-REGISTER.md,QA-EXCELLENCE.md}` | `docs/` |
| `houma-excellence/baseline/{OWNER-APPROVAL.md,SHA256SUMS.txt}` | `baseline/` |
| `houma-genuine-2p5d/{genuine25d.py,REPORT.md,DIRECTING-GATES.md,metrics.json,MANIFEST.sha256}` | `experiments/genuine-2p5d/` |
| `houma-2p5d-investigation/benchmark/{bench.py,REPORT.md,metrics.json}` | `experiments/parallax-benchmark/` |
| `houma-2p5d-investigation/{REPORT.md,directing-transfer.md,upstream-audit.md}` | `experiments/` |

`README.md`, `PROVENANCE.md`, `DEPENDENCIES.md`, `requirements.txt` and
`tests/` were authored for this package.

## Changes on copy-in (only these)

1. `production/episode.py`: caption font path overridable via `HOUMA_FONT`
   env var (default unchanged system Noto path).
2. `production/make_voices.py`, `repeatability/ep3.py`: temporary TTS
   binary overridable via `HOUMA_TTS_BIN` (default unchanged). Temporary
   stems only — ElevenLabs is the selected provider; stems are replaced
   by filename.
3. `experiments/genuine-2p5d/genuine25d.py`,
   `experiments/parallax-benchmark/bench.py`: Houma root now resolves to
   `packages/houma` (`HERE.parents[1]`) instead of sibling
   `houma-excellence/`.
4. `assets-v2/build_assets_v2.py`: legacy props input now
   `../legacy-props/` (D18-restored) instead of `../houma-anim/assets/props`.
5. `production/renderer.py`: docstring path `../docs/DEFECT-REGISTER.md`.
6. `baseline/SHA256SUMS.txt`: absolute workspace paths reduced to basenames
   (hashes unchanged; repo secret scanner rejects absolute home paths).

No logic, cast, script, timing or manifest content was changed.

## Excluded (never commit)

- **Restricted third-party code:** `houma-2p5d-investigation/skill/2-5d-skill/`
  (historias-em-codigo / paullabs custom licence: monetized/client use +
  credit, selling whole/part forbidden). Techniques/directing ideas only,
  clean-room; analysis in `experiments/upstream-audit.md`. Story files in
  that skill are arbitrary Python — never execute unapproved.
- **Copyright-restricted reference media:** Emu War reference video +
  frames/contact sheets, sieusns reference frames,
  `character-gap2/director/comparison-reference.jpg`. Metadata/analysis
  only.
- **Media/binaries (D18 Dropbox instead):** 217-part PNGs, source-gen
  sheets, plates/guides/masks/raw, branding artwork, baseline renders,
  EP2/EP3/Phase-C renders, thumbnails, stills, evidence/QA sheets,
  voice stems (temporary TTS, rights not cleared — private backup only,
  never publish), genuine-2.5D/parallax reference renders, Director
  approved artwork. Parallax benchmark media was already preserved in
  D18 `bundles/houma-2p5d-benchmark-2026-12-24.zip`.
- Disposable render segments (`seg-*/`, `frames*/`), `__pycache__`,
  prepared Obsidian drafts (`houma-excellence/obsidian/` — superseded by
  canonical vault notes), pilot/baseline superseded code
  (`houma-pilot/`, `houma-anim/build_anim.py` — defect history in
  `docs/DEFECT-REGISTER.md`).

## D18 preservation (media home)

Dropbox (private), beside the Obsidian vault:
`Studio Assets/Creative Studio Intelligence/bundles/houma-assets-2026-12-24.zip`,
`.../bundles/houma-episodes-2026-12-24.zip`, indexed with per-file
SHA-256/sizes by
`Studio Assets/Creative Studio Intelligence/manifest/houma-bundle-manifest-2026-12-24.md`.
Earlier evidence index:
`manifest/houma-evidence-manifest-2026-12-24.md`. Local originals are
never deleted during backup.

## Approval status carried with the code

Owner-approved: Director cast/visual (current GPI format only),
Houma GPI priority, ElevenLabs selected / alternative TTS parked.
Everything else here is proposed/experimental: bible, EP2/EP3
(development milestones, not publishable), branding/profile, parallax
adopt-proposal, genuine-2.5D experiment (not final direction).

- 2026-12-25 Dot director intervention (owner-supplied handoff, baseline 95e2d78): shot_contract integrated 75fed12, intervention/The Leak labelled examples, media external D18, silent publishable=false.
