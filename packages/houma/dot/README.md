# Dot production adapter — validated reusable subset

Original technique sources and exact historical scene replays remain in authorized Studio archives; the adapter preserves native renderer, contact, environment and delivery helpers without private story choreography.

| Module | Capability |
|---|---|
| `performance.py` | 2D IK performance rig over registered cast (`Pose`, `draw_actor`, `floor_reach`) |
| `character_faces.py` / `character_look.py` | new expressions (mount first) + material/light layer (`install`, `set_light`) |
| `props2.py` | SVG props, solved anchors/contacts, drip/stream/puddle/rain, atlas prebake |
| `cinema2.py` | plate grade, projected alpha shadows, light wrap compositor |
| `join_chunks.py` / `verify_delivery.py` / `houma_finish.py` | stream-copy shard join, native H/V delivery QC, decode audit + silent VO kit |
| `cafe_build.py` / `exterior_world.py` | procedural Blender café/street/terrace builders (Cycles plates + anchors) |
| `cafe_textures.py` / `cafe_projection.py` / `cafe_finish.py` / `cafe_export_meta.py` | café texture maps, camera projection/anchors, plate finish, stage metadata export |
| `exterior_weather.py` | wet cobbles + registered planter overflow |
| `config.py` / `job.py` / `audio_timing.py` / `proof.py` | new: env paths, deterministic job manifest/shard receipts/resume, hash-keyed stem timing, native H+V proof render |
| `p3_acting.py` | two-carrier/seated/walk solver (Phase 3 import, path-only adaptation) |
| `p3_props.py` + `p3_props_geometry.py` + `p3_props_raster.c` | projected 3D props (sofa/dolly/cushion/receipt), C rasterizer, atlas fallback |
| `p3_props_blender.py` | editable Blender furniture export from same mesh source (no round-trip) |
| `p3_stair_world.py` / `p3_stair_render.py`, `p3_street_world.py` / `p3_street_finish.py` / `exterior_finish.py` | stairwell + street/alley Blender worlds, plate render/finish, aperture matte |
| `ground.py` / `carry.py` / `prop_kit.py` / `staging.py` / `env_kit.py` / `execution.py` | generalized supports, N-carrier carrying/transfer, prop kinds/door/cart, native H/V staging, plate jobs/anchors, chunk/cache/checkpoint planning (asset-free) |
| `grip_motion.py` | grip attachment to actual palm (0 detached), spring secondary motion, keyframe tracks, chair-spin state |
| `barber_props.py` + `barber_props.json` | painted barber prop kinds (scissors/spray/comb/ticket/cape/chair) with grip anchors |
| `insert_contact.py` | macro insert cuff transform and matching thin-forearm extension, preserving actual fingertip anchor; verify rendered continuity |
| `shot_contract.py` | renderer-agnostic shot/event contract: purpose/focus, discrete expression holds, actual-alpha anchor, focus audit — read `../docs/DIRECTOR-CONTRACT.md` before directing |
| `barbershop_world.py` | procedural Blender barbershop set: 5 native plates (wide/medium/close/portrait/portrait_close) + projected anchors; run under `BLENDER_BIN` |


`HOUMA_ASSETS` points at an authorized cast tree or parent with `art/` and `houma-excellence/`. `BLENDER_BIN` is optional for native plate generation, not installed automatically. The proof uses a labelled substitute plate and intentionally silent audio slot. Use `../cli.py` for validate, proof, plates, audio-timing, join and verify-native. No implicit TTS, spend or release. Exact asset/model/timing receipts must be verified before production reuse.
