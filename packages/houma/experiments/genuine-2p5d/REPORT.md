# Houma genuine 2.5D experiment — verdict

Date: 2026-12-24. G0 ($0, nothing published/sent). No external/restricted
code, no installs, no Blender upgrade. Parallax benchmark accepted as
technical experiment only, not creative approval (owner, chat 2026-12-24).

## What was built
`genuine25d.py` — own-code deterministic software 3D renderer
(numpy/PIL/ffmpeg) + Houma's own `renderer.Char` + approved assets-v2 cast
(no redesign). One reusable Moroccan street set: 370 quads, flat stylized
materials shaded by one sun, hanout with striped awning, Arabic sign
«حانوت» (raqm-shaped), stocked shelves, counter, crates, cart, doors, AC
units, trees, laundry, wires, FG pole. Characters are animated textured
planes inside the set (walk gait, IK arms, grip-anchored bag, gaze/blink,
expression swaps) with projected contact shadows and painter depth sort.

Scene (8.0s, 720×1280, 30fps, silent): Amin walks in depth toward the
hanout carrying the bag (0.2–3.6s, grows with perspective) → offers it,
Hassan reaches (3.9–4.85s) → shared world-grip transfer (both hands anchored to one grip point, QA pop fixed), Hassan shocked on transfer (4.95–5.7s) → happy, Amin waves (5.2–8s). Motivated camera:
dolly-in + pan right following Amin, settling on the pair; FG pole/tree give foreground parallax/edge occlusion (neither crosses the characters). Near-plane clipping implemented (ground/
buildings no longer pop at frame edge).

Outputs: `houma-genuine-2p5d-720x1280.mp4` (1.40MB), `qa-sheet.jpg`,
`stills-sheet.jpg`, `compare-parallax-vs-genuine.jpg`, `metrics.json`.
Reproduce: `python3 genuine25d.py render` (frames/ regenerable).

## Measured economics (this VM, shared CPU — wall inflated by contention)
| | genuine 2.5D (this) | depth-warp parallax | static baseline |
|---|---|---|---|
| frames | 240 (8s) | 210 (7s) | 210 |
| ms/frame mean / p95 | 199 / 277 | 132 / 263 | 136 / 263 |
| CPU s | 45.2 | 8.7* | 8.0* |
| peak RSS | 197MB | 274MB | 334MB |
| MP4 | 1.40MB | 4.23MB | 0.56MB |

*Parallax CPU measured under heavier contention (wall≈CPU×3.2 vs genuine
≈1.06), so wall ms/frame ratios mislead: on CPU/frame genuine is
188ms vs parallax 41ms ≈4.5× (independent QA correction). Absolute cost
remains small; MP4 is 3.0× smaller (flat colors compress; no warp). Extrapolation
(labelled): 150s episode ≈ 13 CPU-min at 720×1280 — render is not the
bottleneck either way. Blender route priced separately: local 4.2.8
Eevee cannot run headless (no libEGL); Cycles CPU ≈4.6s/frame at
720×1280/4spp on a 60-box test (≈14.7min for this 8s at 24fps, rough test note not pricing evidence) — genuine
Blender sets are an owner-decision park, not this experiment's route.
Sculta/Bob (executed 2026-12-22, vault notes exist) are geometry
iteration tools, not character-animation/render routes for Houma;
Three.js REFERENCE only (SwiftShader 10.3s/frame in 35-repos R&D).

## Comparison vs parallax-over-plate
- **Coherence:** genuine wins on finish match — flat cast in flat world,
  no sticker-on-photo mismatch, one sun/shadow logic. Parallax plate wins
  on environmental richness/detail (real hanout interior, balconies,
  texture) that our 370-quad set does not yet match; street reads sparse,
  buildings monotonous, no surface texture.
- **Acting:** identical sprite system both; genuine adds walk-in-depth
  scale change and spatial eye-line geometry. Neither fixes P0 acting/
  prop/insert defects from QA-EXCELLENCE (5.5/10).
- **Cinematic potential:** genuine wins — free camera angles, dolly,
  occlusion, reusable set across episodes/aspects (re-block, not crop),
  diegetic sign/numbers in 3D. Parallax pan range capped, warp bends
  verticals, cannot reveal occluded background.
- **Reuse:** set is code (versionable, parametric: recolor/relabel/
  relight variants cheap); plate is one fixed view per generation.
- **Economics:** comparable render, smaller files, higher upfront set-
  dressing cost per location, near-zero marginal per reuse.

## Verdict — PROPOSED second camera/set lane, owner eye-gated (independent QA: PASS as experiment, FAIL as adoption proof)
Genuine 2.5D is viable and economical with existing tools and preserves
cast identity, but this sparse set does not yet prove production adoption.
Proposed, pending owner eye + richer set dressing: use genuine sets where camera movement,
spatial comedy or set reuse matter; keep photographic plates where
environmental richness carries the scene; hybrid (genuine FG/MG geometry
+ plate BG) is the obvious next test. Adoption for a full episode is
owner eye-gated on this MP4 — not claimed as creative approval.
Camera/directing improvements adopted into renderer practice:
`DIRECTING-GATES.md` (phrase-timed action, joke-frame stills, last-second
check, occlusion/contact checklist, angle change per line). Depth-warp
camera v2 + FG pass remain available from the parallax benchmark.

## Defects / limits (honest)
Characters smaller in frame than plate version (camera choice, fixable);
billboard planes always face camera (no true 3/4 turn in depth); painter
sort can misorder intersecting quads (none observed in sampled frames);
sign text is bbox-pasted, not perspective-warped; trees are billboard
ellipses; no audio/lip-sync/captions tested; Hassan bag partly behind
body after hold; street empty of background life. P0s unchanged: owner
ear/ElevenLabs stems, prop-contact generalisation, identity repair
(pyjamas/moustache), insert redraw, tofu, thumbnail system
(QA-EXCELLENCE §P0). Entertainment quality is not proven by this
experiment — story/humor/voice remain the objective, camera supports.

## Knowledge persistence
Canonical note written + read-back verified (see parent report):
AI Workspace `Knowledge/Domains/media-production/production/Houma 2.5D
directing and parallax benchmark.md`, Knowledge Index + Change Log
updated, D18 bundle + manifest in Studio Assets beside vault. This
genuine-2.5D report is the follow-up evidence to append there; source
paths: this directory. GitHub commit blocked on packaging bench.py's
Houma-renderer dependency (plan in D18 manifest); no restricted code,
reference video or credentials committed/uploaded.

## Independent QA + fixes applied
QA verdict PASS owner eye gate as experiment, FAIL adoption proof. Fixed after QA: shared world-grip bag (was sprite-switch pop at 4.85s), ground z-strips so contact shadows survive painter order + stronger alpha, closer camera (less empty road), awning/shelf/sign repositioning, cart legs, pole grounded, Hassan idle arm, economics CPU ratio + Blender arithmetic corrected, comparison sheet labelled full-frame. Remaining QA defects stand: sparse/monotonous set, billboard acting limits, laundry/AC pasted feel, sign bbox-pasted, empty foreground still significant early.
