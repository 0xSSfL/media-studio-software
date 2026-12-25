# Houma composition recipe — staging, proportions, V-blocking, anti-locked-shot

Draft 2026-12-25 (friction lane C/D). **Documentation draft only — no repo edit,
no render.** Sources, repo `media-studio-software` branch
`lane-e/houma-dot-integration-2026-12-25` @ `c57bec2`:
`packages/houma/dot/performance.py`, `dot/cinema2.py`, `dot/props2.py`,
`dot/proof.py`, `dot/config.py`, `assets-v2/manifest.json`,
`assets-v2/README.md`, `DOT-INTEGRATION.md`, `branding/IDENTITY.md`,
`branding/EP2-THUMBNAILS-TITLES.md`; Test-C friction log
`continuation/test-c/FRICTION.md` + its `source/render_scene.py` layout numbers.
QA context supplied by parent: artistic FAIL — silent / flat / thumbnails /
single locked shot / overlap. Every number below is labelled
**[measured]** (read/computed from code or manifest), **[observed]**
(Test-C friction log / its scene code), or **[inferred]** (staging advice
derived from the measured numbers; not owner-approved, needs a proof still).

## 0. Environment contract (the part that was undocumented)

- `HOUMA_ASSETS` (legacy alias `HOUMA_SOURCE`) must point at the cast tree
  (`houma-excellence/`: `production/renderer.py` + `assets-v2/manifest.json`
  + PNGs) or a root containing `houma-excellence/` (also tried:
  `code/content-production/houma-excellence/`, the package dir itself)
  **[measured: `dot/config.py:cast_root()`]**. Media is never in git.
- `performance.py` executes the cast tree's `production/renderer.py` at import
  time to get `PARTS`/`attach()`/`ground_local()`/`ik()` **[measured]**.
  Import failure = wrong `HOUMA_ASSETS`, not a code bug.
- `character_faces.mount(P)` then `character_look.install(P, preset=...)`
  before drawing, if you want the extended expressions / look preset
  **[measured: `dot/proof.py:_init_worker`]**; look preset is process-global,
  not thread-safe — parallelise with processes/shards, never threads
  **[measured: DOT-INTEGRATION limits]**.
- One `CinemaFrame` per plate/camera, reused for every frame; never one per
  frame (grade/vignette/grain are baked once) **[measured: cinema2 docstring]**.
- There is no episode director in the repo (`director2.py` was not imported);
  `cli.py proof|thumbnail|insert` are generic proofs. A new scene = your own
  driver composing the modules below **[measured: DOT-INTEGRATION]**.

## 1. Composition order (per frame)

This is the order Test C had to reverse-engineer; it matches `dot/proof.py`
and Test-C `render_scene.py:frame()` **[observed]**:

1. **Plate**: `frame = cinema.start()` — graded plate copy. Paint/draw any
   *background* set dressing that must sit behind actors (laundry line,
   background clothes, pigeons) now, before actors **[observed]**.
2. **Ground FX under actors**: e.g. `exterior_weather.wet_cobbles(frame, t)`
   before actors **[measured: proof.py]**.
3. **Actors far → near** (painter's order; there is no z-buffer). For each:
   a. Draw the actor on its own transparent tile:
      `res = performance.draw_actor(tile, name, x, ground, h, pose, flip)`.
      `x` = actor centre (neck x), `ground` = sole plane y, `h` = actor
      height in px; all targets in `Pose.hands/grips/feet` are **absolute
      screen px in tile coordinates** **[measured: performance docstring]**.
      Rotation signs are clockwise regardless of `flip`.
   b. Composite with `cinema.actor(frame, tile, xy, feet=[ankles…],
      shadow=…, wrap=…)` — this adds the projected silhouette shadow +
      contact patches + warm/cool edge wrap + film curve. `feet` are
      **foot soles in scene px**; pass `res['ankles'].values()` (offset by
      tile origin if the tile is not full-frame) or the shadow detaches.
   c. Keep `res` — it returns actual solved `grips/wrists/ankles/neck/
      shoulders/hips/knees` and a `restamp(dst, side)` closure.
4. **Held / contact props after their owner actor**, anchored to the *solved*
   grips, not the requested targets: `props2.draw_prop(frame, kind, base_xy,
   width, …)` returns solved anchors (`grip/rim/surface/…`); or draw a
   procedural prop centred on `res['grips'][side]`. Draw the prop's contact
   shadow first (`props2.draw_contact_shadow`) only if it rests on a surface,
   never if held **[measured: props2 docstring]**.
5. **Restamp the gripping hand(s) over the prop**:
   `res['restamp'](frame, 'left'|'right')` redraws that hand art at its solved
   position so fingers wrap the prop (manifest z-order: prop 44, hands 45,
   grip hands 60 **[measured: manifest notes]**). Skip this and the prop
   covers the hand — the classic "floating prop" read.
   ⚠️ `restamp` draws in **original tile coordinates**. If you used a tight
   tile (step 3a with an offset), restamp onto the full frame lands in the
   wrong place unless you restamp onto an offset tile and composite that.
   Test C used full-frame tiles to dodge this, at ~0.53 s/frame cost
   **[observed: FRICTION #9/#11]**. `dot/proof.py` uses a fixed 840×780 tile
   at reference height 600 and rescales — but it never restamps, because its
   prop (table/glass) is not hand-held **[measured]**. Pick one convention
   per scene and write it down; mixing them is the bug.
6. **Foreground occluders** last via `CinemaFrame.finish(frame, foreground)`
   or a plain alpha-composite (FG corners, awning edge, door frame) — this
   is the cheapest depth cue and its absence is part of the "flat" QA fail
   **[inferred from QA + FRICTION honest-quality note]**.
7. **Captions / UI absolutely last**, after FG, in a caption-safe band that
   does not cover feet/props (see §5 checklist). No caption renderer exists
   in repo — RTL shaping works with Pillow+libraqm `direction="rtl"`;
   `…` is missing from Noto Sans Arabic Bold (tofu) — use `،` **[observed]**.

Internal actor z-order (already handled by `draw_actor`, do not redo):
far leg, near leg, far arm, torso, near arm, head **[measured]**.

### Pose fields that matter for staging **[measured]**
`expr, gaze, blink (0–1), head (deg, neck pivot), turn (−1..1), lean (deg,
hip pivot), shift/squat (fractions of h), mouth (0–1, neutral expr only),
hands {side: wrist target}, grips {side: palm-contact target},
wrist {side: deg}, kinds {side: open|fist|grip}, feet {side: ankle target},
elbows/knees {side: pole vector}, hip_roll`. No auto-bob/blink/shadow —
caller owns timing. `floor_reach(name,x,ground,h,contact,amount,flip)`
stages a one-knee floor lunge and returns `(screen_x, Pose)`; contact
typically 0–0.15 h above the foot plane **[measured: its docstring]**.

## 2. Proportions & reach table

`h` in `draw_actor` scales by `s = h / ground_y` where `ground_y` is the
manifest front-view ground line **[measured: performance.py `s=h/gl`]**.
So fractions below are "height above sole plane ÷ h" computed from
`assets-v2/manifest.json: characters.<name>.front` attach points
**[measured — arithmetic on manifest, 2026-12-25]**:

| fraction of h | Amin | Souad | Hassan | Taher |
|---|---|---|---|---|
| head canvas w × h | .49 × .53 | .52 × .60 | .53 × .60 | .47 × .45 |
| torso top | .53 | .48 | .48 | .59 |
| neck pivot | .50 | .38 ⚠️ | .44 | .56 |
| shoulder | .48 | .42 | .42 | .54 |
| hip | .27 | .15 | .13 | .30 |
| knee | .15 | .09 | .08 | .16 |
| ankle | .02 | .02 | .03 | .02 |
| wrist at rest | .29 | .27 | .23 | .29 |
| shoulder span (w) | .31 | .37 | .33 | .17 |
| torso width (2·trx) | .30 | .37 | .35 | .17 |
| ankle span (w) | .15 | .04 | .19 | .08 |
| arm upper+lower | .10+.10=.20 | .08+.08=.16 | .11+.10=.21 | .13+.13=.26 |
| leg upper+lower | .12+.13=.25 | .06+.07=.13 | .05+.06=.10 | .14+.14=.28 |
| max wrist height (arm straight up) | .68 | .58 | .63 | .79 |
| max wrist lateral from centre | .35 | .35 | .38 | .34 |

Reading the table (staging consequences):

- **The head is ~half the actor** (canvas .45–.60 h tall, .47–.53 h wide)
  **[measured]**; Test C: "head ≈ half of actor height, neck/shoulder ≈
  ground − 0.49 h" for Amin **[observed]** — matches .48–.50 above.
  Anything staged "at head height" (line, shelf, sign) must be computed
  from these fractions, not human anatomy. A laundry line an actor pins
  to must sit ≤ max wrist height: ≤ ~0.62 h for Amin with a bent elbow
  **[inferred: .68 straight-arm minus working bend]** — Test C's first V
  layout put the line unreachable for exactly this reason **[observed]**.
- ⚠️ **Souad's neck pivot (.38) sits below her shoulders (.42)** — hijab
  chin-overlap (120 px in build config vs 45–55 for others) **[measured]**.
  Never stage Souad by neck; use shoulder (.42) / torso top (.48).
  Hassan/Souad legs are tiny (.10–.13 h total): squat/lunge/floor reach
  reads mostly as torso lean, and `floor_reach` is only proof-tested near
  Amin proportions **[measured: floor_reach comment]**.
- **Reach is short and silent.** Arm total .16–.26 h; a grip target farther
  than that from the shoulder is clamped by IK and `draw_actor` returns the
  *actual* grip with **no reachable flag** **[measured + observed FRICTION
  #5]**. Rule: after every draw, assert
  `dist(res['grips'][side], requested) < 0.02 h` in your driver and log
  violations per shot **[inferred]** — eyeballing stills is how unreachable
  gags ship. (API fix proposed in the gap spec.)
- **Silhouette width for overlap math** ≈ head width .47–.53 h, not torso
  width. Two same-depth actors need centre spacing ≥ ~0.55 h to keep heads
  from touching; ≥ 0.65 h for a readable gap with gestures **[inferred
  from head widths; AUDIT.md S2 already demanded head spacing ≥ 40 px at
  1080p after "heads nearly touch"]**.
- Grip point sits ~33 px below wrist pivot in source hand art
  (Amin hand 56×96, grip (28, 49.9), pivot y 17) **[measured]** — i.e.
  palm contact ≈ wrist + ~0.03 h along hand direction; `Pose.grips`
  already accounts for this, `Pose.hands` does not.

## 3. V-format (1080×1920) three-actor blocking — depth-stagger rules

Problem **[observed: FRICTION #8]**: three ~0.5 h-wide heads in 1080 px.
At h = 0.45·1920 = 864 px, head width ≈ 0.5·864 ≈ 432 px; three abreast
= 1296 px > frame. Same-ground, same-scale three-shot **cannot** fit
without overlap — stagger is mandatory, not stylistic **[measured math]**.

Rules **[inferred, anchored to Test-C's working numbers]**:

1. **One actor per depth plane.** Far actor: ground higher on screen
   (smaller ground y) *and* smaller h; near actor: ground lower, larger h.
   Test-C V wide that worked **[observed]**: h = .45 H; Hassan far —
   ground .795 H, h-scale .80, x .85 W; Amin mid — ground .86 H, x .23 W;
   Souad near — ground .875 H, h×.97, x .54 W. Med/close: h = .54 H,
   Hassan ground .875/h-scale .82, Souad ground .955.
   Generalise: depth step ≈ 0.06–0.08 H of ground rise + 0.80–0.85×
   h-scale per plane back **[inferred]**.
2. **Heads must not share a horizontal band.** With stagger, far head
   bottom should clear near head top or sit in a horizontal gap; check
   head *rectangles* (centre ± .25 h, top = ground − ~1.0 h … ground −
   .5 h), not actor centres **[inferred]**. Test C's first pass hid Hassan
   entirely behind Souad **[observed]** — that is a head-rectangle failure.
3. **Draw far → near** (§1.3) so occlusion reads as depth; the near actor
   may overlap the far actor's torso/legs, never the far face.
4. **Keep faces out of the caption band and the top UI band.** Reserve
   bottom ~12% H for captions **[inferred; proof.py puts V caption at
   H−120]**; no face centre below .80 H in V.
5. **H and V are separate blocking, shared assets** — never centre-crop.
   Test-C H wide: ground .88 H, h .60 H, x = .27/.55/.78 W (spacing
   .28 W = 538 px ≈ 0.83 h — comfortable) **[observed]**. Re-block per
   format per shot; the scene-config anchors must differ per format.
6. **Entrances in V**: enter along the actor's own depth plane (x-lerp at
   constant ground/h-scale), not diagonally across planes, or scale/ground
   mismatch reads as sliding **[inferred; walk gap spec covers feet]**.

## 4. Anti-locked-shot / anti-overlap checklist

QA fail included "single locked shot" and "overlap" **[parent-supplied]**.
Per episode/scene, before render **[inferred checklist; shot vocabulary
observed in Test C: wide→medium→insert→medium→close→wide]**:

- [ ] Shot list has ≥ 3 distinct framings (wide / medium / close or insert)
      and no single framing holds > ~40% of runtime. A cut is a new
      `CinemaFrame` plate crop or new layout dict — cheap; use it.
- [ ] Every shot change also changes at least one of: actor scale (h),
      ground line, camera-side (flip/eyeline), foreground occluder.
      Same plate + same layout + new caption = locked shot.
- [ ] Insert/close-up for the plant and the payoff prop (pin popping, key
      jingle) — `cinema2_insert.py` exists for illustrated inserts
      **[measured]**; do not play the gag only at wide scale.
- [ ] Reaction shot after the gag beat (face, not group) — BIBLE §1:
      silence/reaction is a joke **[measured: BIBLE]**.
- [ ] Head-rectangle overlap test per shot (§3.2) at *both* formats;
      spacing ≥ .55 h same-plane, faces never occluded.
- [ ] Reach assertion per grip (§2) logged; zero silent clamps.
- [ ] Feet on a ground plane that matches the plate horizon; shadow feet =
      solved ankles; no actor floating above/below their plane-mates.
- [ ] FG occluder or set piece in ≥ half the shots (anti-flat); light
      direction (`CinemaFrame light=`) matches painted sun/plate
      **[observed: light=(−.7,−1) matched Test-C dawn plate]**.
- [ ] Caption band clear of faces, feet, hero prop in every shot;
      captions never the only thing that changes for > 4 s.
- [ ] Listener life: blink/gaze/mouth on non-speakers; no frozen group
      hold (DEFECT-REGISTER H-21/H-22 class) **[measured: repo docs]**.
- [ ] Silent ≠ publishable: silent slot is a timing scaffold only;
      ElevenLabs stems + owner eye/ear gate remain **[measured:
      DOT-INTEGRATION]**. Do not let a packaging-gate PASS read as
      artistic PASS.

## 5. Thumbnail baseline rules

Owner-accepted baseline (2026-12-25, per parent/memory): final thumbnail
refinement accepted as visual quality baseline — Concept B preferred for
the locked-out episode, A cinematic, C mobile readability; reusable
approaches, not templates; thumbnail faithful to episode. Repo system
that produced them **[measured: branding/IDENTITY.md §5,
EP2-THUMBNAILS-TITLES.md]**:

1. One problem, one face, ≤ 3 Darija words; text = a spoken line from the
   episode (تسد عليا! / عاوتاني؟!), never a summary, never repeated in title.
2. Focal hierarchy: biggest face = who has the problem, second = reactor,
   third element = one prop. Max 3 faces + 1 prop; all-four-equal fails
   at 320 px (explicitly rejected).
3. Honest expression/prop: only what the episode contains; no spoiler
   (cap-key version held), no fake asset (pyjamas not shown — no approved
   pyjama asset), no exact-number lie («40 مفتاح؟!» rejected vs "forty-ish").
4. Lead head ≥ 40% of frame height; text pill top-centre in lead colour;
   environment plate behind, slightly darkened; bottom-right clear
   (duration badge). Cream text only on red/magenta/orange/door-teal/ink.
5. Mobile gate: export 1280×720 **and** proof 320×180; if words/problem
   don't read at 320 it fails. `cinema2_cover.py` additionally proofs
   320 + 160 px, colour and greyscale **[measured]**.
6. Vertical: recompose 1080×1920 (pill top third, lead face centre, prop
   lower third), never centre-crop the landscape thumb.
7. Cast colours on thumbs = approved cast (red cap / magenta hijab /
   navy cap+orange / green+glasses), **not** BIBLE §2 — see
   BIBLE-CORRECTIONS.md. Saturated colour = characters + one pill only.
8. Title ≤ ~55 Arabic chars, no thumb-text repeat, no emoji/ALL-CAPS;
   episode number in description/playlist, not title.

## 6. Performance note

Full-frame actor tiles + cinema shadow/wrap ≈ 0.53 s/frame at 1920×1080
warm **[observed]**; proof render ≈ 0.8 s/frame/shard-worker with
continuously-changing poses, handoff director ≈ 0.19 s/frame with
quantized poses **[measured: DOT-INTEGRATION]**. Shard by process
(`dot/job.py` manifest/resume, `join_chunks.py` stream-copy join exist)
**[measured]**; quantize pose parameters to hit caches **[inferred]**.


## C2 traps (2026-12-25)
- `flip=True` swaps hand sides: mirror grip targets or IK silently clamps.
- Souad cannot floor-pick (arm 0.16h); bounce/raise props to her hands.
- Wide-prop side grips near top rim, not mid-height.
- `exterior_*_front.png` = transparent FG occluder, plate is `.jpg`.
- `cli.py join` needs picture-only chunks; mux silent slot after join.
- Caption glyph check: `…`, `—` missing Noto Sans Arabic Bold; `؟` missing Noto Kufi Arabic Bold.
