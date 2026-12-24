# Houma vs 2.5D candidates — bounded own-code benchmark

Date: 2026-12-24. G0 ($0, nothing published/sent). **No external code was
executed, installed or cloned.** The skill at `../skill/2-5d-skill/` was read
as plain text only (SKILL.md, references/directing.md, references/engine.md,
LICENSE); its `scripts/short.py` was not run. Approved Director cast and
street plate preserved, no redesign.

## What was built

`bench.py` (own code, PIL/numpy/ffmpeg) + Houma's own production renderer
(`houma-excellence/production/renderer.py` Char: IK limbs, grip-anchored
props, gaze/blink, contact shadow) + assets-v2 (217 parts) + plate
`01-street-hanout-wide-day` + its fg-mask.

Technique under test — **depth-warp multiplane parallax**: per-pixel
horizontal shift of the plate proportional to an authored depth map
(sky/roofs 0.22 → near pavement 1.0, receding street right pulled farther),
camera pan −58→+58px + push-in 1.00→1.07 over 7s, characters riding the
local ground-depth rate, extracted FG pole (fg-mask) sweeping right→left
in front at 5.1–6.9s as an occlusion pass.

Scene (7.0s, 720×1280, 30fps, silent): Amin walks in planted-foot carrying
the bag (0–2.6s) → offers it, Hassan reaches (2.7–3.55s) → bag anchor
switches at one shared grip point, Hassan shocked reaction timed to the
transfer (3.55–4.25s) → Hassan happy, Amin waves (4.25–7s) → FG pole pass
occludes both (~5.8s) and exits clean. Grounded crate + contact shadows
under feet/bag/crate throughout.

Outputs: `houma-2p5d-parallax-720x1280.mp4`,
`houma-2p5d-baseline-720x1280.mp4` (identical animation, static flat plate,
no FG pass), `qa-sheet-parallax.jpg`, `qa-sheet-baseline.jpg`,
`qa-compare.jpg`, `metrics.json`. Frame dirs deleted after encode
(regenerable: `python3 bench.py parallax baseline`).

## Measured cost (this VM, 4 CPU shared / 1.5 CPU quota, no GPU)

| | parallax | static baseline |
|---|---|---|
| frames | 210 (7.0s, 720×1280, 30fps) | 210 |
| render wall | 27.7s | 28.7s |
| render CPU | 8.7s | 8.0s |
| ms/frame mean / p95 | 132 / 263 | 136 / 263 |
| peak RSS | 274 MB | 334 MB |
| intermediate JPG frames | 53.7 MB | 53.9 MB |
| MP4 (x264 crf20 veryfast) | 4.23 MB | 0.56 MB |

Wall ≈ CPU×3.2: shared-CPU contention dominates; CPU time is the honest
comparator. Parallax costs ~+9% CPU over static — negligible. The real
cost is bitrate: **7.6× larger MP4** at equal CRF (whole-frame warp motion
defeats inter-frame prediction). At episode scale that is upload/storage,
not render, pain; mitigate with slower preset / higher CRF / smaller pan.
Extrapolation (labelled, not measured): 150s episode ≈ 3.2 CPU-min render
at 720×1280 — render time is not Houma's bottleneck.

## Visual QA (contact sheets, frames 0/45/80/105/118/140/175/195/209)

PASS: parallax readable vs baseline (bg buildings drift slower than
pavement/pole; compare sheet 0s vs 7s); walk stride planted, no slide
visible in stills; bag handle in grip hand at every sampled frame,
handover with no jump (shared grip point); reaction sequence
neutral→suspicious→shocked→happy timed to transfer; FG pole genuinely
occludes Hassan at 5.8s and exits; crate grounded with shadow; cast
identity/anchors unchanged; final frame clean, faces uncovered.

Defects / limits (honest): flat cut-outs on a photographic plate still
read as composite — parallax does not fix the QA 5.5/10 lighting/finish
mismatch; bag is small and its handle contact is thin at mobile size;
FG pole is thick/dark and its pass is a wipe, not a motivated camera move
past a real pole; depth warp subtly bends verticals and cannot reveal
occluded background (overscan crop hides edges, pan range is capped);
heads still sit close at handover; top third remains buildings; no audio,
lip-sync, captions or inserts tested here — floating-prop/insert/static-
montage blockers from QA-EXCELLENCE are **not** addressed by camera work.

## Candidate comparison

| Candidate | Parallax/occlusion | Cast/identity | Cost & risk | Verdict |
|---|---|---|---|---|
| Current Houma PIL renderer (crop-window camera over plate) | Fake pan only; fg-mask occlusion exists but unused as a pass | Approved cast, IK/grips/gaze already built | Cheapest; QA 5.5/10, cinema 4.5/10 | Keep as base |
| **Own depth-warp multiplane (this bench)** | Real fg/mg/bg differential + FG pass, no new assets | Unchanged | +9% CPU, 7.6× bitrate, warp artifacts capped pan | **ADOPT as camera v2** |
| Skill's engine (historias-em-codigo, Blender painted 3D sets + flat chars) | True 3D sets, occlusion wipes (EMENDAS), word-timed jokes, fg/mg/bg directing | Its own cast/sets; Houma cast would need re-rigging as planes | Licence: monetized use allowed but **may not be sold**, credit retained — conflicts with studio commercial optionality; requires **Blender 5+**, local is **4.2.8 LTS** (`~/workspace/tools/blender-dl/`); skill itself warns final render takes hours; Portuguese engine | REJECT engine; ADOPT directing rules (below) |
| Own Blender 3D set + billboard cast (local 4.2.8) | True parallax, shadows, DOF | Cast as textured planes; expressions = texture swaps, IK lost unless re-rigged | Set modelling/texturing per location is the real cost; CPU Eevee render unmeasured | PARK — only if owner eye rejects warp |
| Three.js billboards in 3D set | True parallax in WebGL | Same plane problem | Existing lane per 35-animation-repos REPORT ("already have"); no gaming GPU → software-GL ceiling; deterministic capture must be engineered; solves no character acting | REFERENCE only |
| Skia | 2D canvas only, no depth | — | No Houma notes found in workspace search; would replace PIL, gain nothing for parallax | REJECT for this problem |
| Sculta | — | — | **No notes found** in workspace/memory search — GAP, not evaluated | GAP |
| Bob | — | — | Binary v1.1.1 present (`~/workspace/tools/bob/`), standalone lane in Architecture V1 notes; not executed here (external-code ban) — capability unverified in this bench | GAP |

## Recommendation

1. Adopt depth-warp camera + FG occluder pass into the Houma renderer
   (per-plate authored depth map; plates already ship fg-masks and staging
   numbers). Keep pan modest (≤±60px at 720p) to bound warp/bitrate cost.
2. Adopt the skill's **directing** rules, which are free and licence-clean
   as ideas: action keyed to the spoken word's frame (start 4–8f early),
   fg/mg/bg in every shot, occlusion-wipe scene changes, still checklist
   (hands touch, feet grounded, faces uncovered) before draft.
3. Do not adopt the external engine: licence no-sell clause, Blender 5+
   vs local 4.2.8, hours-long renders, cast re-rig — all cost, no identity
   gain.
4. Camera is not the top blocker. QA P0s remain prop-contact
   generalisation, insert finish, identity details (pyjamas/moustache),
   montage rebuild, voice/ear gate. Parallax lifts cinema feel; it does
   not lift 5.5/10 alone.
5. Next gate if owner approves the look: one episode shot re-rendered with
   camera v2 + word-timed reactions, owner eye/ear, then decide Blender-set
   park vs warp production.

Owner eye still required: motion quality, pole-pass taste, and whether
parallax reads as cinema or as sliding plate can only be judged watching
the MP4 — contact sheets cannot prove it.
