# Gap spec — walk cycle / locomotion + prop & environment library

Draft 2026-12-25 (friction lane C/D). **Spec only — no repo edit, no
render, no implementation.** Repo state: `media-studio-software` branch
`lane-e/houma-dot-integration-2026-12-25` @ `c57bec2`, paths relative to
`packages/houma/`. Evidence labels: **[measured]** code/manifest,
**[observed]** Test-C friction log, **[inferred]** proposal.

## 1. What exists today

### Locomotion: nothing
- `dot/performance.py` exposes `Pose`, `draw_actor`, `floor_reach`.
  `Pose.feet` allows per-ankle screen targets and IK solves knees, so a
  gait is *expressible* frame-by-frame — but no helper generates one
  **[measured]**. No walk/gait/stride symbol anywhere in `dot/`
  **[measured: grep]**.
- Docs never state walking is unsupported **[observed: FRICTION #6]**.
  Result in Test C: entrances = x-lerp + bob, sliding feet.
- Prior art in repo history is a known defect, not a solution:
  DEFECT-REGISTER H-07 "front-facing sideways shuffle, legs ±16° about
  hip, feet arc/lift/skate, arms on hips"; H-02 Hassan slides, whole
  body bobs incl. feet; QA-EXCELLENCE "front-facing shuffle walk…
  entrances slide in cropped from frame edge; no weight/contact feel"
  **[measured: docs]**.
- Assets that a gait can use: front leg upper/lower + foot parts with
  pivots, `body-side`/`head-side`/`full-side` profile art (minimal face,
  dot eye — "use for walk/profile silhouettes") **[measured: manifest,
  assets-v2/README]**. But `draw_actor` only rigs the **front** parts;
  side art is unrigged whole-body **[measured]**.
- Proportions constrain gait design **[measured: manifest, see
  COMPOSITION-RECIPE §2]**: leg totals Amin .25 h, Souad .13 h,
  Hassan .10 h, Taher .28 h. Hassan/Souad stride length is physically
  tiny; a human-proportioned stride will detach hips or skate.

### Props: two disconnected systems, neither is a library
1. **`dot/props2.py`** — 9 hand-authored SVG props for *Just One Drop*:
   `glass, waterglass, tray, basin, umbrella, can, plant, table, saucer`
   (`SPECS` dict) with solved anchors, `draw_prop/draw_drip/draw_stream/
   draw_puddle/draw_window_rain/draw_cord/draw_contact_shadow`,
   atlas prebake to `$HOUMA_ASSETS/art/props2-atlas`, librsvg/Cairo or
   Inkscape rasterisation **[measured]**. Good contact model
   (`base_xy` = authored bottom-centre pivot, anchors share the sprite
   transform) — but episode-flavoured, café/rain only, and importing it
   resolves `ATLAS` from env at module load **[measured]**.
2. **assets-v2 props** — exactly 2 PNGs: `bag`, `crate` (repaired 4×
   upscales, softer than cast, grip pivots in manifest) **[measured]**.
- Everything else is per-scene procedural drawing: Test C hand-drew
  shirt, clothespins, laundry basket, mint pot, laundry line and the
  whole rooftop plate — "the single biggest chunk of work"
  **[observed: FRICTION #7]**. EP2/EP3 similarly drew notebook, envelope,
  tea, chair, cat, scale, ledger inside episode code
  **[measured: repeatability/ECONOMICS.md]**.
- Environments: Blender builders (`dot/cafe_build.py`,
  `exterior_world.py`) imported but **Blender not installed on this VM**,
  Eevee unavailable headless, ~100 s/plate in handoff, 9 Phase-2 plates
  missing **[measured: DOT-INTEGRATION]**. Procedural 2D plate is
  currently the only route for a new location **[observed]**.
- Adjacent gaps that compound both: no reachable-flag on grips
  **[observed #5]**, no caption/voice-slot timing driver **[observed
  #10]**, `scene-config` `plate` is free text and cannot honestly
  express a procedural plate **[observed #12]**.

## 2. Walk-cycle gap spec

### Requirement
An actor can enter, cross, approach a prop/person, and exit — in H and V,
at any depth plane — with planted-foot contact (no skate), weight shift,
arm counter-swing (or held-prop arms), and a clean stop into a dialogue
pose. Front/three-quarter readability for dialogue; profile only for
crossing silhouettes (asset limit above).

### Minimal API proposal **[inferred]**

```python
# dot/locomotion.py (new, pure functions over performance.Pose; no drawing)
@dataclass
class WalkState:
    x: float; ground: float; h: float; flip: bool
    phase: float          # 0..1 gait cycle
    speed_h: float        # actor-heights per second actually travelled
    planted: dict         # side -> ankle screen pos of stance foot

def walk_pose(name, state, t, *, carry=None, base_pose=None) -> tuple[Pose, WalkState]:
    """Advance gait to time t; return Pose with feet/lean/shift/head set.
    Caller still owns x(t) path; helper owns feet so stance foot is
    stationary in screen space between steps."""

def stride_length_h(name) -> float:
    """Max believable stride from leg total: ~1.4 * leg_total_h(name)
    (Amin ~.35, Souad ~.18, Hassan ~.15, Taher ~.39). Speed = stride *
    cadence; if path speed exceeds it, caller must slow path or accept
    a run cycle — never stretch stride silently."""

def approach(name, x0, x1, ground, h, *, flip, stop_gap_h=0.35) -> list[WalkState]:
    """Step-planned arrival: integer steps landing at x1 - stop_gap,
    final feet = dialogue stance, no last-step slide."""
```

Design rules:
- **Stance foot pinned in screen space** for its contact interval
  (≥3 frames/step at 24 fps — DEFECT-REGISTER H-07 acceptance test);
  swing foot arcs with knee pole forward; pelvis `shift` toward stance
  side, `squat` bob at double-support, `lean` into travel direction,
  head counter-tilt. All expressible via existing `Pose` fields
  **[measured]** — this is a timing/kinematics helper, not new art.
- **Cadence from stride, not vice versa.** Short-legged cast
  (Hassan/Souad) = short quick steps or staged closer to destination;
  document per-character `stride_length_h` from manifest leg totals so
  directors block entrances within believable distance **[inferred]**.
- **Carry mode**: `carry='both'|'left'|'right'` freezes those arms to
  grip targets (bag/crate/basket) and removes counter-swing on that
  side; grip targets move with pelvis bob so prop doesn't float.
- **Stop/start easing**: first/last step half-stride; never tween a
  planted actor (same rule `floor_reach` already states **[measured]**).
- **Depth-plane walks**: ground/h constant during a crossing; plane
  change = cut or doorway occlusion, not diagonal scale-lerp
  **[inferred, COMPOSITION-RECIPE §3.6]**.
- Return reach/contact diagnostics with the pose (see §4).

### Acceptance tests (before any episode use)
1. Walk strip at 8 fps: planted foot moves < 2 px/frame during contact;
   feet alternate; no whole-body bob incl. feet (H-02 regression).
2. Entrance → stop → dialogue pose with no positional pop; exit same.
3. Carry crate (Hassan) and bag (Souad) without grip drift > .01 h.
4. H and V, far and near plane, all four characters (Hassan/Souad
   short-leg case explicitly).
5. Owner eye check on a 4 s proof before scaling — internal metrics are
   not artistic approval.

## 3. Prop / environment library gap spec

### Requirement
A new scene should *select* props and a plate, not redraw its world.
Every prop: authored pivot, named anchors (grip/rim/surface/base),
design width, flip/tilt behaviour, contact-shadow policy, and a
provenance/rights line. Every plate: native H+V, horizon/ground-plane
anchors, light direction, FG occluder layer.

### Minimal API proposal **[inferred]**

```python
# dot/props_library.py — registry over props2 SVG + assets-v2 PNG + new SVG
@dataclass(frozen=True)
class PropSpec:
    kind: str                 # 'basket', 'clothespin', 'shirt', ...
    source: str               # 'props2-svg' | 'assets-v2-png' | 'library-svg'
    design_w: int; design_h: int
    pivot: tuple[float, float]        # authored, normalised
    anchors: dict[str, tuple]         # grip/rim/surface/... normalised
    held: bool; rests_on: str | None  # 'floor'|'table'|None
    provenance: str

def list_props() -> list[PropSpec]: ...
def draw(frame, kind, base_xy, width, *, tilt=0., flip=False, state=None) -> dict:
    """Same contract as props2.draw_prop: returns solved anchors in
    screen px. state = open_frac/fill/flap etc. per kind."""
def anchors(kind, base_xy, width, *, tilt=0., flip=False, state=None) -> dict: ...
```

- **Unify, don't replace**: wrap `props2.draw_prop/anchors` for its 9
  kinds and manifest bag/crate behind the same `draw/anchors`
  signature; new props are SVG in the props2 style (portable, atlas-
  prebakeable, no external assets) **[inferred]**.
- **Priority prop set** (from Test-C + EP2/EP3 redraw evidence)
  **[observed/measured]**: laundry basket, clothespin, shirt/garment
  (flap state), mint pot, tea glass already exists — add: notebook/
  daftar, envelope, plastic chair, key + key ring, phone, bread bag,
  rubbish bag, cat (silhouette poses), hanout scale, crate exists.
  Each ships with a contact still (actor grip + restamp) as proof.
- **Garment/cloth state** is the hard case (shirt on line / flying /
  draped over head): spec `state={'flap':0..1,'drape':0..1}` with
  anchors `pin_left/pin_right/hem`; drape-over-head offset derived
  from head fractions (COMPOSITION-RECIPE §2), not eyeballed per scene
  **[inferred; Test C first drape "sat like a hat, face visible"]**.
- **Environment kit**: procedural-plate helpers (sky gradient, horizon,
  floor band, parapet/wall, FG corners) parameterised by
  `(W,H,horizon,light)` returning `(plate, anchors{ground, horizon,
  line…}, foreground)`; Blender plates remain the premium route when
  `BLENDER_BIN` exists. Scene-config `plate` field should accept
  `procedural:<kit>:<params>` as a typed value, validated **[inferred;
  observed #12]**.
- **Registry file** (`props-library.json` in repo, media in
  `HOUMA_ASSETS`): kind → spec + provenance + rights status
  (`unknown-no-use` default per repo AGENTS). No prop enters an episode
  without a registry line.

### Acceptance tests
1. Each prop drawn at 3 widths, flipped/tilted, anchors verified
   against pixels (props2 already unit-tests anchors **[measured]** —
   extend, don't fork).
2. Held-prop contact still per prop: grip solved, restamp over prop,
   reach assertion passes.
3. One new-location scene built **only** from library props + plate kit
   by a fresh agent from docs alone (repeat Test-C method); friction
   log is the pass/fail evidence.

## 4. Cross-cutting micro-API (cheap, high value) **[inferred]**

```python
# performance.draw_actor return dict: add
'reachable': {side: bool},        # grip within .02h of requested
'reach_error_h': {side: float},
# new helper
def anatomy(name) -> dict: ...    # fractions table (COMPOSITION-RECIPE §2)
                                  # computed from manifest, single source
```

Plus: document unsupported things in DOT-INTEGRATION limits (walking,
captions, voice timing) so the next fresh agent doesn't discover them
by failure **[observed: FRICTION #6/#10]**.

## 5. Sequencing recommendation

1. `anatomy()` + reachable flags + docs limits (hours, unblocks staging).
2. Walk helper + acceptance strip (unblocks entrances/exits everywhere).
3. Prop registry wrapping existing 11 props, then priority set.
4. Plate kit + typed scene-config plate.
Each step: proof still/strip → independent QA → owner eye → only then
episode use. No step requires Blender, new cast art, or a redesign.
