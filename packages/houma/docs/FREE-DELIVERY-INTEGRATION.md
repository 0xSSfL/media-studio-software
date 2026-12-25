# Houma Free Delivery integration — capability catalogue (2026-12-25)

Provenance: owner-supplied Phase 3 *Free Delivery* delivery
(`Houma-Free-Delivery-Complete.zip`, Drive sha256 `1280f23c…`;
canonical `source/Houma-Free-Delivery-final-source.zip` 619 entries
sha256 `459beed5…`; playbook `HOUMA-STUDIO-PRODUCTION-PLAYBOOK.md`
sha256 `675ad3c5…`). Masters silent, not publishable: H 184 s
1920×1080 24 fps (4,416 f), V 16 s native 1080×1920 (384 f).
Hybrid: Blender plates + registered 2D cast + projected 3D props +
illustrated inserts. Not full-3D, not physics, not a generic
storyboard engine. Media never in git (`HOUMA_ASSETS`, `BLENDER_BIN`).

## Implemented + tested (executed 2026-12-25, this VM)

| Capability | Evidence |
|---|---|
| Archive/manifest verification | Outer ZIP CRC ok, `DELIVERED-SHA256.txt` 26/26 ok incl. playbook; canonical 619 files, `PHASE3-SHA256.json` 618/618 ok; Phase-2 manifest 458 ok + 8 absent (recording-kit/output, not in P3 snapshot) |
| Representative reproduction (Validation A) | director3 frames H-840 carry / H-1584 strain insert / H-2160 stairs / H-3264 receipt reveal / V-960 vs masters: PSNR 36.7–39.9 dB (CRF21 encode-loss level), staging visually identical |
| Acting solver (`p3_acting`) | imported; integrated proof grip/feet error 0 px (below) |
| Projected props (`p3_props*`, C raster) | sofa/dolly/cushion/receipt anchors+draw in proof; cc present, atlas fallback otherwise |
| Props Blender export (`p3_props_blender`) | Blender 4.2.8 export ok (12.1 s wall, contested CPU), 524 KB packed .blend |
| Stair blend inspect | 663 objects, 9 collections, 9 cameras, 6 packed images, no text scripts; written by Blender 4.3 — 4.2.8 warns data loss |
| Generalized carry/ground/prop/staging/env/execution (`carry/ground/prop_kit/staging/env_kit/execution`) | 12 asset-free unit tests pass; cast-gated test passes with `HOUMA_ASSETS` |
| Integrated interfaces (Validation B) | H: Souad+Taher crate up real stair plate (different carriers/prop/params), feasible, grip/feet 0 px. V: Amin+Hassan sofa native portrait alley, feasible, 0 px. Cover thumbnail metrics 320/160 px |
| Repo regression | existing houma tests 34 ok (2 skipped) before integration copy |

## Imported, partially verified / blocked

| Capability | Status |
|---|---|
| Stair plate regeneration | `stair_H` regenerated samples 8, PSNR 55.3 dB vs canonical plate (Blender 4.2.8, 6m51s wall contested); full 7-plate set not re-rendered |
| Street/alley world rebuild | imported, compile-checked; not rebuilt here (CPU contention, plate exists) |
| Café/exterior rebuild | Phase-2 modules already in repo; not re-rendered here |
| `p3_cinema` inserts/cover regeneration | imported; insert frames extracted + reproduced via director3; standalone insert re-render not run (needs librsvg/Inkscape — absent here; atlas/C path only) |
| Blender-edit → episode mesh round-trip | **does not exist**; .blend is editable catalogue, mesh source is `p3_props_geometry.py` |
| Voice | ElevenLabs selected, no takes; silent slot never publishable |
| Full portrait edit | only 16 s native range exists; inserts are H-only |

## Interfaces

```python
import performance as P
from character_faces import mount
from character_look import install, set_light
mount(P); install(P, 'cafe'); set_light(P, 'terrace')  # process-local

from p3_acting import StairGround, carry_pair, prestage_load, walk_block, seated_block, composite_block
from p3_props import anchors3, draw3
from carry import Carrier, LoadTrack, LoadKey, carry_group, prestage_general, Transfer
from ground import SupportGround, FlatGround
from prop_kit import draw_box_prop, door_anchors, register_kind
```

Rule: geometry → anchors → feasible targets → solved endpoints →
compositing. Check `residual`/`feet_error`; unreachable = fix blocking.

Limits: 2D cast, mouth ≠ lip-sync, `_one` hand is right-hand solver
with per-name constants tuned to Amin/Hassan (other carriers work,
re-measure bands), box prop is staging tier not hero mesh, look
preset process-local, director3 is an episode example.
