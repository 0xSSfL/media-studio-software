# Houma Dot integration — capability catalogue (2026-12-25)

Provenance: owner-supplied handoff 2026-12-25 (Phase 1 *One at a Time*
96 s, Phase 2 *Light Tea* 72 s, knowledge transfer). Owner accepted
Phase 2 as visual benchmark; masters are **silent**, not publishable.
This increment integrates the *contract layer* only. The extracted
handoff available to this lane contained source `.py`/JSON/docs but
**no `.blend`, plates, cast PNGs or masters**, so rendering could not
be re-run or verified here — Dot renderer code is therefore catalogued
as handoff-present / implemented-unverified in this repo, not copied
blindly. Episode-specific code (`director2.py`, story cues) is not
reusable capability and stays out.

Status key: **in-repo** = shipped + tested here · **handoff** = present
in handoff code, proven there, pending import + asset restore + proof.

## In-repo now

### Scene config / specialist contract / receipt validators
- Purpose: freeze interfaces before parallel work; native H/V, frame
  clock, solved contacts, voice-slot honesty.
- Inputs: `houma-scene-config/1`, `houma-specialist-contract/1`,
  `houma-production-receipt/1` JSON. Outputs: error list / JSON envelope.
- Deps: stdlib only. Example: `examples/scene-config.example.json`,
  `python3 cli.py validate-scene examples/scene-config.example.json`.
- Limitations: shape/rules only; no artistic or rights judgement.

### Packaging gate (`packaging_gate.py`, CLI `gate`/`package`)
- Purpose: ffprobe-verified delivery shape for original animation;
  FAIL packages nothing (modelled on clipping `package_clip.py`).
- Inputs: master file + declared intent (format H/V, fps, frames,
  duration, audio any/required/silent-slot). Outputs: measured facts,
  issues, `packaging-gate.json` evidence on PASS.
- Deps: ffprobe. Example: `python3 cli.py gate master.mp4 --format H
  --fps 24 --expected-frames 1728 --audio silent-slot`.
- Limitations: silence itself, cadence, quality, rights not measured.

### JSON CLI (`cli.py`)
- `validate-scene|validate-contract|validate-receipt|gate|package`,
  `houma-cli/1` envelope, exit 0/1. Rendering deliberately not exposed
  until assets + renderer are imported and proof-rendered.

## Handoff capabilities (pending import)

| Capability | Purpose / inputs → outputs | Deps | Limitations |
|---|---|---|---|
| Procedural Blender environments (`cafe_build.py`, `exterior_world.py`, `cafe_textures.py`) | Parametric café/street/terrace geometry+materials+lights → packed `.blend`, native H/V Cycles plates | Blender 4.3.2 Cycles CPU, Pillow/NumPy | Static plates; ~100 s/plate at 20–30 spp in handoff env; Eevee unavailable on studio VM; distant view is painted map |
| Camera/anchor contract (`cafe_projection.py`, `art/*_anchors.json`) | Real H/V cameras → normalized anchors, world points, FG mattes | Blender matrices | H anchor ≠ V anchor; new lens = new plate+anchors |
| IK performance rig (`performance.py`, Phase 1) | Pose/grips/feet targets → solved palms/ankles, restamp | assets-v2 217 parts, Pillow/NumPy | 2D, hand kinds limited, targets may be unreachable — use solved pins |
| Material/face layer (`character_look.py`, `character_faces.py`) | Lighting presets + 4 new expressions over locked cast | performance rig; mount-before-install order | Process-global preset, not thread-safe; mouth ≠ lip-sync |
| SVG props + contacts (`props2.py`) | 9 prop variants, 93 raster states → transformed actual anchors | librsvg/Cairo or atlas | Contact must be solved; no physics |
| Cinema compositor (`cinema2.py`) | Plate grade, alpha floor shadow, FG occlusion, captions → native frames | Pillow/NumPy/SciPy | Ground plane approximate; no per-pixel relight |
| Water/weather (`director2` helpers, `exterior_weather.py`) | Drips/streams/overflow along projected paths | anchors | Downward-path QA ≠ fluid simulation |
| Illustrated insert + thumbnail (`cinema2_insert.py`, `cinema2_cover.py`) | Hand-authored SVG acting insert, poster thumb H/V | local SVG rasteriser | Pose-specific art; locked H insert stream is benchmark, regen ≠ identical |
| Shard render + join + verify (`join_chunks.py`, `verify_delivery.py`) | H/V frame shards → stream-copy master, decode/frame/caption QA | ffmpeg/ffprobe | Compat rules now in `scene_config.check_shard_compatibility`; full verify not yet ported |

## Next increment (gated)
Restore assets (D18/handoff bundle, hash-verified) → import renderer
modules behind `cli.py render` with `HOUMA_ASSETS`/`BLENDER_BIN` env →
6 s native H/V proof → independent QA → owner eye/ear → only then
upgrade inventory classes. Voice: ElevenLabs slots replace silent
placeholders; timing must key on stem hash.
