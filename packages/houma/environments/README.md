# Houma environments — clean neighborhood plates

Empty background plates for the Houma animation. **No baked characters, no
baked cart, no vehicles.** Ordinary modern Moroccan houma (cream apartment
blocks, roller shutters, AC units, tiled pavement, blue awnings), coherent
stylized 3D-looking simplified rendering, warm daylight. Explicitly **not**
painterly medina / zellige / arches.

All plates 1152×2048 (9:16), matching the existing renderer. Cash $0 (G0):
4 image-model plates + deterministic colour grades; nothing published/sent.

## What was wrong before, and what this fixes

Old plates (`houma-anim/backgrounds/bg-*.webp`, QA REVIEW-V3):

- Orange cart **baked into every plate** → duplicate cart when the drawn cart
  moves/parks; animator had to clone-patch it out (visible seams).
- Baked crates/produce outside the hanout, baked motorbike + car (wide).
- No real doorway: Taher's door was drawn/cloned over the fence — hard
  rectangular facade patch, fence stubs, **floating grey step** (wide),
  tan seam above door + wall seam (medium).
- One street angle only → episode middle monotony; shade was an overlay,
  not in the plate.

Now:

- **01 street/hanout wide** — same corner, cart/crates/motorbike/car and
  their shadows removed; pavement + street completely empty.
- **02 café corner** — new angle, same buildings/palette; counter + espresso
  machine inside, 2 table/chair sets at the edges only, centre clear.
- **03 apartment entrance** — Taher's doorway as real architecture: recessed
  jambs with depth, teal door ajar to a dim stairwell (stairs + handrail),
  mailboxes + intercom, **threshold step flush and grounded**, hanout edge
  at far right for continuity. The clone-patch `with_door()` is obsolete.
- **04 bakery + barber** — khobz shelves in the bakery window (the bread
  Taher can't go buy), barber pole + empty chair; story-ready, not dozens
  of locations. Add further plates only when a script needs one.

Residual honesty: plate 03's "rented shade" reads as doorway recess shade +
tree dapple on the left pavement, **not** a hard shade band across the queue
spot. For the shade-rent beat keep a soft shade overlay (existing
`shade_overlay`) aligned to the doorway, or stage the queue in the dapple —
do not claim the plate alone sells "into the shade". Café chairs/tables and
shop interiors are baked set dressing at the edges (location identity);
staging centre is clear on every plate. No text/signage anywhere (nothing
to misspell); shop identity is read from goods/awning/pole.

## Files

- `plates/<id>-{day,morning,evening}.webp` — 4 plates × 3 light variants.
  Morning/evening are **colour grades of the day plate** (geometry, shadows
  and ground lines identical — deliberate, so staging never drifts between
  variants). Morning = cooler/brighter; evening = warm, darker, vignette.
  They are not re-lit scenes: shadow *direction* does not change.
- `guides/<id>-guide.jpg` — annotated composition guide per plate (below).
- `masks/<id>-fg-mask.png` — white = baked foreground occluder (pole/tree
  edge). Clip an entering/exiting character with it so they pass *behind*
  the pole instead of over it. Café mask is empty (canopy is top-only).
- `contact-sheet.jpg` — all 12 variants at a glance.
- `manifest.json` — machine-readable staging data (same numbers as below).
- `raw/` — the 4 unmodified image-model outputs (provenance).
- `build_plates.py` — regenerates plates/grades/guides/masks/sheet/manifest
  from `raw/` deterministically.

## Camera / composition guide (all plates)

- Eye-level camera (~1.6 m), horizon ≈ y 950–1010, buildings left, street
  receding to a vanishing point at right (~x 1020, y 960) on 01/02/04;
  03 is a flatter medium on the doorway (no street depth — use it for the
  queue/trapped beats, cut to 01 for travel).
- Depth layers: **FG** pole/tree-canopy framing at left edge (occlusion
  entrances) → **MG** shopfront/doorway + main staging pavement →
  **BG** receding street/apartments right. Keep speakers in MG, extras
  between threshold and MG lines, entrances from FG-left (behind pole) or
  BG-right (down the street, scaling up as they approach).
- Lower ~300 px is the caption safe area: main speakers' feet at or above
  the MG line keep faces clear of burned captions.
- One angle per location is intentional (progressive, not dozens). Camera
  variety = plate change (01 wide → 03 medium → 02/04 new location) +
  scale/crop within a plate, not fake pans across a still.

## Staging / ground lines (1152×2048 px, from `manifest.json`)

Character height = full-body px at that ground line; interpolate linearly
between lines when walking toward/away from camera.

| Plate | Horizon | Threshold ground (BG) | MG ground | FG ground | Char h @thr/MG/FG |
|---|---|---|---|---|---|
| 01 street-hanout-wide | 965 | 1235 | 1500 | 1860 | 430 / 600 / 800 |
| 02 cafe-corner | 950 | 1185 | 1500 | 1860 | 450 / 600 / 800 |
| 03 apartment-entrance | 1010 | 1245 | 1550 | 1900 | 470 / 630 / 830 |
| 04 bakery-barber | 960 | 1185 | 1500 | 1860 | 450 / 600 / 800 |

Plate 03 doorway box: x 455–685, y 655–1245. Taher stands on the threshold
(y≈1245, h≈470, head ≈ y 775 — clear of the queue if queue feet are at
MG 1550 with heads below y≈920). Queue across x 380–760 at MG blocks the
door visually while his head/shoulders stay readable above them.

## Shadow direction (binding for character contact shadows)

Sun from **upper-right** on every plate/variant; cast shadows fall toward
**lower-left**. Character contact shadow: soft ellipse offset down-left of
the feet (centre ≈ feet + (−0.18·char_h, +0.02·char_h)), never centred,
never to the right. Tree dapple already on the pavement is part of the
plate — don't add a second dapple layer. In the doorway recess (03) and
under awnings, drop contact-shadow opacity ~50% (ambient shade).

## Renderer integration note

In `houma-anim/build_anim.py`: point `BGS` at `plates/*-day.webp`
(wide=01, medium=03 for doorway/queue shots, café/bakery for new beats),
delete the cart clone-patches (`patched_wide`/`patched_medium`) and
`with_door()` — no baked cart to remove, doorway is in plate 03. Keep
`shade_overlay` only for the shade-rent beat (see residual above), aligned
to doorway x 455–685. Ground/height numbers above replace the old
hard-coded grounds; re-check speaker framing after the swap (plates are
cleaner but the hanout sits slightly higher in 01 than in the old wide).

## Progressive next plates (only when a script needs them)

Interior hanout counter reverse · stairwell interior · rooftop/terrace ·
night variant (true re-light, not a grade) · rain. Each new plate: same
style prompt anchors (cream houma, blue awning, sun upper-right, empty
lower half, no text/people/carts), then add its staging row here +
`manifest.json` via `build_plates.py`.

Staging numbers validated by composite test (cast full.png at threshold/MG heights on plate 03: feet planted on step/pavement, doorway head clear above MG cast).
