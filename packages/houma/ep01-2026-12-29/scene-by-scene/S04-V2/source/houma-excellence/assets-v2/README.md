# Houma assets-v2 — Director cast, animation-ready layered raster parts

Cast preserved exactly (owner-approved 2026-12-24): Amin (red backwards cap,
teal stripes) · Souad (magenta hijab, yellow dress) · Hassan (navy cap,
orange, moustache) · Taher (big round glasses, green). No redesign.

## How built
1. `source-gen/` — one identity-locked model sheet per character generated
   from the approved cast + expression sheets (front / three-quarter / side
   full body with FREE arms and hands, no baked props + 6 large expression
   heads). Hassan's crate and Souad's bag are no longer baked into bodies.
2. `build_assets_v2.py` — cream keying with un-blended matte, part
   segmentation, hidden-joint artwork, face-layer extraction, prop repair.
   Re-runnable: `python3 build_assets_v2.py` (needs numpy/scipy/Pillow).
3. `make_validation.py` — contact sheets + rig proof renders.

## Contents (217 parts, see manifest.json for pivots/z-order/attach points)
Per character (53–54 PNGs): full-front/three-quarter/side, head-cast,
head-{neutral,happy,shocked,angry,suspicious,sad} (~490–536px wide, was
~180px), head-base (blank face), head-no-accessory, accessory layer,
brows-/eyes-/mouth- per expression (full head-size canvases, head-centre
pivot — stack on head-base), lids-closed, eyes-closed-arcs, torso (closed
silhouette, top arc reconstructed behind head), arm-{l,r}-upper/lower,
hand-{l,r}-open/grip/fist, leg-{l,r}-upper/lower, foot-{l,r},
head/body for three-quarter and side views.
Props: bag (handle redrawn, arm fragment removed, grip pivot at handle top),
crate (torso fragments removed, hand-bite clone-stamped, grip points in
manifest).

## Rig rules
- Rotate limbs around manifest pivots. Shoulder/hip stubs extend under the
  torso and elbow/knee/wrist/ankle ends have rounded caps, so rotation
  reveals joint artwork, not cut edges. Keep z-order from manifest
  (legs 10, far arm 20, torso 30, near arm 40, prop 44, hands 45, head 50,
  face 55–57, grip hands 60).
- Front attach points (shoulder/elbow/wrist/hip/knee/ankle, neck) are in
  manifest `characters.<name>.front.attach_front`, in full-front coordinates.
- Mouth set for lip-sync: mouth-neutral/happy/shocked/angry/suspicious/sad.
  Hassan's moustache travels with his mouth layer.
- Grip hands have a slot at the grip point: place slot over bag handle /
  crate edge, hand layer above prop.

## Known limits
- Side profiles have minimal face features in the generated sheets (dot
  eye) — use for walk/profile silhouettes; front/three-quarter for dialogue.
- Taher's accessory-glasses includes brows (inseparable line art); per-
  expression brows layers are still provided.
- Props are repaired 4x upscales of the approved v1 props — softer than the
  character parts. Regenerate props at character resolution if they get
  close-ups.
- Souad brows-angry is a thin sliver (angry brows merge into eye line art);
  use head-angry or eyes-angry+brows-suspicious for that beat.
