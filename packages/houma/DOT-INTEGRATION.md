# Houma Dot integration — capability catalogue (2026-12-25, continuation)

Provenance: owner-supplied handoff 2026-12-25 (Phase 1 *One at a Time*,
Phase 2 *Light Tea*). Owner accepted Phase 2 as visual benchmark;
masters are **silent**, not publishable. Registration ≠ implementation:
this increment imported the actual production modules into `dot/`
(see `dot/README.md` for the module map) and proof-rendered them.
Episode-specific code (`director2.py`, story cues) was **not** imported.

Asset reality, unchanged: extracted handoff = 143 files code-only;
Archive restored 2026-12-25 from owner Google Drive Houma-Complete.zip
(537,722,016 B, sha256 20439509…c64): Phase-2 manifest 466/466
SHA-256 verified, incl. 9 Blender plates + 3 .blend + masters. Cast (252 files) is
hash-identical in the local `houma-excellence` tree. Media is never in
git: `HOUMA_ASSETS` points at the cast/art trees, `BLENDER_BIN` at
Blender (`dot/config.py`).

## Implemented + tested (executed here, 2026-12-25)

| Capability | Evidence |
|---|---|
| IK performance rig + faces + look (`dot/performance.py`, `character_faces.py`, `character_look.py`) | unit test draws Amin w/ grip+tracking expr (cast-gated); proof render below |
| SVG props/contacts/drip (`dot/props2.py`), cinema compositor (`dot/cinema2.py`), wet cobbles (`dot/exterior_weather.py`) | unit tests (anchors, draw, shadow/wrap, weather pixels); proof render |
| Native H+V proof render (`cli.py render\|proof`, `dot/proof.py`) | 4 s, 96 f @24 fps, 1920×1080 + 1080×1920, generic staging on registered cast, **labelled substitute Phase-1 plate**, silent 48 kHz slot; `houma_finish.audit` ok both, packaging gate PASS both, `verify_delivery.compare_native` ok (not a crop). Shards: 4 parallel, 76.4 s wall; total CLI 164 s incl. audits |
| Job manifest/resume (`dot/job.py`) | deterministic job_id (canonical-JSON sha256, no timestamps); shard receipts hash-verified; rerun rendered 0 / skipped 4; tampered shard invalidates (unit test) |
| Shard join + delivery verify (`dot/join_chunks.py`, `verify_delivery.py`, `houma_finish.py`) | stream-copy join in proof; CLI `join`, `verify-native` |
| Illustrated insert (`cli.py insert`, `dot/cinema2_insert.py`) | 72/72 f native H on substitute plate, full decode pass (80 s here) |
| Thumbnail/cover (`cli.py thumbnail`, `dot/cinema2_cover.py`) | cover + 320 px + mobile sheet on substitute plate (14 s); pose-specific art, branding/title still proposed |
| Café textures (`dot/cafe_textures.py`, `cli.py plates --textures-only`) | 8/8 maps regenerated (unit test + CLI) |
| Camera projection (`dot/cafe_projection.py`) | unit test vs synthetic stage JSON; real `cafe_stage.json` is in the missing assets |
| Audio stem timing (`dot/audio_timing.py`, `cli.py audio-timing`) | ffprobe duration + volumedetect peak, sha256-keyed (same-name new take ⇒ new key, unit test); silent stem ⇒ `publishable: false` |
| Contract layer + packaging gate (`scene_config.py`, `packaging_gate.py`, CLI validators) | previous increment; unchanged |

## Imported but blocked / unverified

| Capability | Blocker |
|---|---|
| Blender plate builders (`dot/cafe_build.py`, `exterior_world.py`, + `cafe_finish.py`, `cafe_export_meta.py`) | Imported + compile-tested only. No Blender on this VM (`cli.py plates` fails honestly naming `BLENDER_BIN`); handoff used 4.3.2 Cycles, Eevee unavailable headless. Exact Phase-2 plates/masters remain blocked until assets restore or an approved Blender rebuild. |
| Phase-2 visual claims (café interior, rain, light wrap on real plates, drip contact) | Unverifiable without the 9 plates; substitute-plate proof cannot validate them. |
| Planter overflow (`exterior_weather.mint_overflow`) | Imported, windows parameterised; needs missing terrace anchor JSON to execute. |
| Voice | ElevenLabs selected; no approved takes integrated. Silent slot is never publishable (`audio_timing`, scene config, gate all enforce). |
| Publishable episode | Needs plates (or rebuild), voice, rights, owner eye/ear, independent QA. |

## CLI

```bash
export HOUMA_ASSETS=/path/to/houma-excellence   # cast tree (or root with art/)
python3 cli.py proof --out-dir OUT --seconds 4 --workers 4   # resume-safe
python3 cli.py thumbnail --out-dir OUT --substitute          # or --plate cafe_wide.png
python3 cli.py insert --out-dir OUT --format H --substitute
python3 cli.py plates --textures-only                        # full: needs BLENDER_BIN
python3 cli.py audio-timing stem1.wav stem2.wav
python3 cli.py join shard0.mp4 shard1.mp4 --format H --frames 96 --output master.mp4
python3 cli.py verify-native --landscape H.mp4 --portrait V.mp4 --frames 96 --board sheet.jpg
python3 cli.py validate-scene examples/scene-config.example.json
python3 cli.py gate master.mp4 --format H --fps 24 --expected-frames 1728 --audio silent-slot
```

Limits: 2D cast, mouth ≠ lip-sync, hand kinds limited, process-global
look preset (not thread-safe — shards are processes), proof staging is
generic (not an episode director), render cost here ≈0.8 s/frame/shard
worker for continuously-changing poses (cache-defeating); handoff
director measured ≈0.19 s/frame with quantized poses.


## Archive completion increment (2026-12-25)
- `dot/director2.py` imported (Light Tea director, HOUMA_ASSETS root),
  CLI `light-tea --out-dir DIR`: parallel H+V shards + join/verify,
  native 1920x1080 + 1080x1920, silent never publishable.
- Test A original reproduction vs masters: PSNR 56.6 dB (H), SSIM
  0.9996 (V), 1728f/72s both, join verify PASS.
- Friction docs: docs/COMPOSITION-RECIPE.md (composition order,
  proportions/reach, V blocking, anti-locked-shot, thumbnail baseline),
  docs/BIBLE-CORRECTIONS.md (cast identity exact), docs/WALK-CYCLE-
  PROP-LIBRARY-GAP.md; `dot/walk.py` minimal gait helper (stance-pin).

## Phase 3 + barber-queue integration (2026-12-25)

Free Delivery staging copied per its director checklist, plus
`grip_motion`/`barber_props` (character lane, 0px grips) and
`barbershop_world` (env lane, 5 native plates + anchors). Full
catalogue/status/limits: `docs/FREE-DELIVERY-INTEGRATION.md`.
`director3.py`/`p3_cinema.py` are episode examples, not generic
engines. CLI surface for free-delivery/plates not wired (episode
director needs story/cues from assets root) — open decision.
