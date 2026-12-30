# Houma — production package (private)

## Current EP01 workflow

**Start with [The Invitation — Director R1c](ep01-2026-12-29/README.md).** The owner selected the original expressive cartoon style and R1c for S01–S06 on 30 December 2026. Preserve approved character artwork and Fish Audio dialogue stems; S07–S08 require separate review. Earlier 3D work and EP2/EP3 remain historical or opt-in examples, not the active production direction. Private assets and the production index are in Google Drive; do not write to Dropbox.

---

## Historical package architecture (25 December 2026)

Own-code renderer, character-asset pipeline, environment plates pipeline and
episode production for **Houma (الحومة)**, the GPI primary creative priority.
Identity unchanged: owner-approved Director cast/visual language for the
current GPI storytelling format (2026-12-24, `baseline/OWNER-APPROVAL.md`);
do not redesign the characters.

Dot integration (2026-12-25): production modules imported in `dot/`
(performance/faces/look/props2/cinema2/insert/cover/join/verify/Blender
builders/textures/projection/weather) behind `cli.py
proof|thumbnail|insert|plates|audio-timing|join|verify-native`
(`HOUMA_ASSETS`/`BLENDER_BIN`); Phase-3 Free Delivery + barber-queue modules integrated 2026-12-25
(generalized carry/ground/prop/staging/env/execution, grip motion,
barber props, barbershop Blender world; `director3`/`p3_cinema` are
labelled episode examples) — catalogue in
`docs/FREE-DELIVERY-INTEGRATION.md`. Director contract: `docs/DIRECTOR-CONTRACT.md` + `dot/shot_contract.py` (read before directing; blind silent-motion gate). Contract/gate layer in `scene_config.py`
/ `packaging_gate.py`. Native H+V proof executed on a labelled
substitute Phase-1 plate (9 Blender plates missing, silent, not
publishable); catalogue + blocked list in `DOT-INTEGRATION.md`.

## Historical status (25 December, not the current EP01)

- **EP2 / EP3 are development milestones, not publishable.** Independent QA:
  EP2 internal proof PASS, publishable FAIL (5.5/10, `docs/QA-EXCELLENCE.md`);
  EP3 is a repeatability proof (self-check stills, no independent QA yet).
  Owner eye/ear verdicts are still missing for both.
- **Voice:** ElevenLabs is the selected provider. Current per-line stems are
  temporary built-in-TTS placeholders (rights not cleared for publishing);
  replace `voice/<line>-<speaker>.mp3` files with ElevenLabs takes of the
  same names and rebuild — timing re-derives from stem durations.
- **Camera options, none final:** clean plates + crop camera (production),
  depth-warp parallax benchmark and genuine-2.5D experiment
  (`experiments/`, measured, proposed/experimental — genuine 2.5D is an
  experiment, not the final direction; no owner verdict yet).
- Branding/thumbnail system and channel profile are **proposed**
  (`branding/channel-profile.houma.proposed.json` is not an approved
  profile; handle unverified).

## Layout

```text
production/     renderer.py (v2), episode.py (EP2 + Phase C), lines.py,
                audio_synth.py, extras.py, make_voices.py, out/*.srt
repeatability/  ep3.py (EP3, reuses production/ wholesale), SCRIPT-EP3.md
assets-v2/      build_assets_v2.py, make_validation.py, manifest.json
                (217 parts: 54+54+54+53 character + 2 props; PNG media in D18)
environments/   build_plates.py, manifest.json (4 plates x 3 grades; media in D18)
branding/       build_branding.py, brand-tokens.json, proposed profile/docs
story/          SCRIPT-EP2.md, PREMISES.md (P1->EP2, P2->EP3)
docs/           BIBLE.md (proposed v1; section 2 anchors stale vs approved
                cast), AUDIT.md, DEFECT-REGISTER.md (H-01..H-24),
                QA-EXCELLENCE.md
baseline/       OWNER-APPROVAL.md, SHA256SUMS.txt (baseline media in D18)
experiments/    genuine-2p5d/ + parallax-benchmark/ own code + reports;
                REPORT.md / directing-transfer.md / upstream-audit.md
tests/          stdlib-only package tests (no assets needed)
```

Media (character parts, plates, approved artwork, episode/benchmark
reference renders, voice stems) is **not in git**. It is preserved in the
approved Dropbox D18 Studio Assets bundles (see Reproduction step 1 and
`PROVENANCE.md` for exact bundle names/manifests).

## Legacy reproduction (historical archive, not the current Drive workflow)

Requirements: Python 3.12, Pillow + numpy (scipy only to rebuild assets-v2),
ffmpeg/ffprobe on PATH, Noto Arabic + DejaVu fonts (see `DEPENDENCIES.md`).
Nothing is installed automatically.

1. Restore media from Dropbox D18 (private, beside the Obsidian vault):
   `Studio Assets/Creative Studio Intelligence/bundles/houma-assets-2026-12-24.zip`
   and `.../bundles/houma-episodes-2026-12-24.zip`, indexed by
   `Studio Assets/Creative Studio Intelligence/manifest/houma-bundle-manifest-2026-12-24.md`
   (per-file SHA-256 + sizes). Unzip so the trees land as:
   `assets-v2/{amin,souad,hassan,taher,props,refs,source-gen}/`,
   `environments/{plates,guides,masks,raw}/`, `branding/` artwork,
   `baseline/` media, `legacy-props/` (houma-anim props, asset-rebuild
   input), `production/{voice,stills,out}/`, `repeatability/{voice,stills,out}/`,
   `evidence/`, `qa-evidence/`, `approved-artwork/` (Director sheets),
   `experiments/genuine-2p5d/` reference media. Verify hashes against the
   D18 manifest after restore.
2. Sanity without media: `python3 -m unittest discover -s tests`
   (from this directory; also wired into repo-root `make test`).
3. EP2 (from `production/`): voice stems come from the D18 bundle, or
   regenerate temporary stems with `python3 make_voices.py`
   (`HOUMA_TTS_BIN` overrides the temporary TTS binary; ElevenLabs stems
   replace by filename). Then chunk-render + assemble as documented in
   `production/README.md` (`episode.py chunk/assemble/timing/stills`,
   `extras.py` for thumbnails/before-after).
4. EP3 (from `repeatability/`): `python3 ep3.py voices|timing|chunk|assemble|thumb|stills`
   (see `repeatability/README.md`).
5. Rebuild assets/plates/branding only if needed:
   `assets-v2/build_assets_v2.py` (needs `source-gen/` + `legacy-props/`,
   scipy), `assets-v2/make_validation.py`, `environments/build_plates.py`
   (needs `raw/`), `branding/build_branding.py` (needs assets + plates).
   Rebuilding regenerates manifests — diff before trusting.
6. Experiments: `experiments/parallax-benchmark/bench.py parallax baseline`,
   `experiments/genuine-2p5d/genuine25d.py` (both need restored
   assets-v2 + plates; metrics in each `metrics.json` / `REPORT.md`).

Font override: `HOUMA_FONT=/path/to/NotoSansArabic-Bold.ttf` for episode
captions; other scripts use documented system font paths
(`DEPENDENCIES.md`).

## Boundaries

- No credentials, third-party code/media, model weights or large binaries
  in this package. The restricted external 2.5D skill
  (historias-em-codigo / paullabs) and copyright-restricted reference
  media (Emu War, sieusns frames) are **excluded** — metadata/analysis
  only in `experiments/` reports. See `PROVENANCE.md`.
- Generated plates/artwork need صور توضيحية disclosure where the format
  requires it; temporary TTS must never be published.
- Knowledge/decisions canon: Obsidian AI Workspace
  `Knowledge/Domains/media-production/production/Houma production bible, assets and episode evidence.md`
  and `Houma 2.5D directing and parallax benchmark.md`.
