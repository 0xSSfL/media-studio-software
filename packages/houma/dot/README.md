# dot/ — imported Dot production modules (2026-12-25)

Provenance: owner-supplied Dot handoff, Phase 2 *Light Tea*
`02-Light-Tea/source/editable-project/source/` (performance rig lineage
Phase 1 *One at a Time* `houma-premium`). Imported production tools and preserved episode examples: `director2.py` and its Light Tea story cues are present for the explicit `cli.py light-tea` replay, not a generic scene engine. The original adaptations were path/config only (`config.py`:
`HOUMA_ASSETS`, `BLENDER_BIN`, `HOUMA_STAGE_JSON`), plus
`mint_overflow` windows parameterised and cover output renamed
episode-neutral. Everything else is the handoff code as delivered.

| Module | Capability |
|---|---|
| `performance.py` | 2D IK performance rig over registered cast (`Pose`, `draw_actor`, `floor_reach`) |
| `character_faces.py` / `character_look.py` | new expressions (mount first) + material/light layer (`install`, `set_light`) |
| `props2.py` | SVG props, solved anchors/contacts, drip/stream/puddle/rain, atlas prebake |
| `cinema2.py` | plate grade, projected alpha shadows, light wrap compositor |
| `cinema2_insert.py` / `cinema2_cover.py` | illustrated cuff insert (72 f) / cover-thumbnail art |
| `join_chunks.py` / `verify_delivery.py` / `houma_finish.py` | stream-copy shard join, native H/V delivery QC, decode audit + silent VO kit |
| `cafe_build.py` / `exterior_world.py` | procedural Blender café/street/terrace builders (Cycles plates + anchors) |
| `cafe_textures.py` / `cafe_projection.py` / `cafe_finish.py` / `cafe_export_meta.py` | café texture maps, camera projection/anchors, plate finish, stage metadata export |
| `exterior_weather.py` | wet cobbles + registered planter overflow |
| `config.py` / `job.py` / `audio_timing.py` / `proof.py` | new: env paths, deterministic job manifest/shard receipts/resume, hash-keyed stem timing, native H+V proof render |
| `p3_acting.py` | two-carrier/seated/walk solver (Phase 3 import, path-only adaptation) |
| `p3_props.py` + `p3_props_geometry.py` + `p3_props_raster.c` / `p3_cinema_strain_raster.c` | projected 3D props (sofa/dolly/cushion/receipt), C rasterizer, atlas fallback; locked strain-insert shader |
| `p3_props_blender.py` | editable Blender furniture export from same mesh source (no round-trip) |
| `p3_stair_world.py` / `p3_stair_render.py`, `p3_street_world.py` / `p3_street_finish.py` / `exterior_finish.py` | stairwell + street/alley Blender worlds, plate render/finish, aperture matte |
| `director3.py` / `p3_cinema.py` | **EPISODE EXAMPLES** (Free Delivery director, illustrated inserts/cover) — not generic engines |
| `ground.py` / `carry.py` / `prop_kit.py` / `staging.py` / `env_kit.py` / `execution.py` | generalized supports, N-carrier carrying/transfer, prop kinds/door/cart, native H/V staging, plate jobs/anchors, chunk/cache/checkpoint planning (asset-free) |
| `grip_motion.py` | grip attachment to actual palm (0 detached), spring secondary motion, keyframe tracks, chair-spin state |
| `barber_props.py` + `barber_props.json` | painted barber prop kinds (scissors/spray/comb/ticket/cape/chair) with grip anchors |
| `insert_contact.py` | macro insert cuff transform and matching thin-forearm extension, preserving actual fingertip anchor; verify rendered continuity |
| `shot_contract.py` | renderer-agnostic shot/event contract: purpose/focus, discrete expression holds, actual-alpha anchor, focus audit — read `../docs/DIRECTOR-CONTRACT.md` before directing |
| `barbershop_world.py` | procedural Blender barbershop set: 5 native plates (wide/medium/close/portrait/portrait_close) + projected anchors; run under `BLENDER_BIN` |

Assets are **not in git**. `HOUMA_ASSETS` = cast tree
(`houma-excellence/`: `production/renderer.py` + `assets-v2/`) or a root
containing it plus `art/` (Phase-2 plates/anchors/atlas). The 9 Blender
plates were missing from the extracted handoff (395/466 manifest files
absent); until restored or rebuilt with Blender 4.3+ (`BLENDER_BIN`),
plate-dependent paths fail honestly and the proof render uses a
labelled Phase-1 substitute plate. Silent audio is never publishable.

Entry point: `../cli.py render|proof|thumbnail|insert|plates|audio-timing|join|verify-native`. Proof manifests v2 fingerprint source/art/plate/atlas and runtime configuration before shard resume; old v1 receipts are invalidated. Freeze inputs during the render. The native delivery CLI requires full decode, dimensions, cadence and frame count before the framing comparison. Audio-timing v2 measures signal/timing only, including the gap/name in its key; non-silence is not publishability.
Status/limits: `../DOT-INTEGRATION.md` + `../docs/FREE-DELIVERY-INTEGRATION.md`.

For voice-driven graphic aperture, see `packages/voice/voice_dynamics.py` and the director contract. The material/rig updates retain measured silence and do not assert precise phoneme sync.
