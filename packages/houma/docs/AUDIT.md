# Houma — shot-by-shot audit (Director cast, proof 25s + episode 100s)

Date: 2026-12-24. Auditor: Houma audit team (independent of builder).
Scope: **no redesign.** Owner-approved Director cast is locked and enjoyed:
Amin (striped shirt, red cap — asset folder `cap-striped`), Souad (magenta
hijab, yellow dress — `hijab-yellow`), Hassan the vendor (orange —
`vendor-orange`), Taher (glasses, green — `glasses-green`). This audit is
about why the *animation/compositing/staging* around that cast falls short,
shot by shot, with evidence and a correction + regression test per defect.
Companion file: `DEFECT-REGISTER.md` (grouped IDs H-01…H-24, priorities,
regression tests). Evidence: `evidence/01…08*.jpg` (frames extracted by the
auditor from the actual MP4s, labelled with shot + timestamp).

## What was inspected (actual files, not builder claims)

- `houma-anim/out/scene-25s-1080x1920.mp4` — 25.000s, 1080×1920, 30fps,
  h264 + AAC mono. `episode-100s-1080x1920.mp4` — 100.000s, same spec.
  (ffprobe-verified by auditor.)
- `houma-excellence/baseline/` — archived cast-sheet/expressions + 720p
  scene/episode; `SHA256SUMS.txt` re-verified OK (all 5 files). Baseline is
  the same build as `houma-anim/out` 720p, so findings apply to both.
- `character-gap2/director/` — cast-sheet, expressions, street-wide,
  interaction-contact, shot0–5 (the approved look / staging reference).
- `houma-anim/build_anim.py` (1142 lines, the renderer), `extract_assets.py`
  output in `assets/` + `manifest.json`, `backgrounds/` plates,
  `script/SCRIPT.md`, `timing.json`, SRTs, `out/REPORT.md`, `qa/REVIEW*.md`.
- Auditor's own extractions: one frame per shot (S1–S9, E1–E27), 19 defect
  crops, and motion strips (walk, mouth, cart-push, exchange, queue entry).

**Listening limitation (disclosed): I cannot listen.** Darija pronunciation,
voice casting and mix quality are NOT audited. Audio findings below are
signal/timing only (presence, level: scene mean −21.1 dB / max −0.5 dB;
episode mean −21.5 dB / max −1.1 dB; silence gaps measured with
`silencedetect`). Per owner direction, the current TTS is temporary,
ElevenLabs voices are selected later, and **TTS alternatives are
deprioritised — not audited here.** Mouth-to-audio is envelope openness,
not phoneme lip-sync; that visual fact is audited, the voices are not.

## Verdict in one paragraph

The cast and the joke structure work — that is why the proof is enjoyable.
What does not yet work is *contact*: hands do not grip, bags do not hang
from hands, feet do not plant, the cart is not pushed by anybody, Hassan
cannot move his arms at all, and the photographic plates keep supplying a
second, wrongly-scaled cart and a doorway that is pasted on. Almost every
defect below is one of five root causes: (1) Hassan's arms+crate are baked
into his body artwork; (2) expression heads are ~half cast resolution and
are upscaled ~2×; (3) limbs are stick parts cut at the torso silhouette, so
rotation reveals the cut; (4) props are anchored to invented points
(`natural_hand`, fixed xy) instead of to a visible hand, with a drawn
hand-dot pasted over the knot to fake the grip; (5) backgrounds are
photographic plates with the cart (and no doorway) baked in, patched by
cloning, so perspective/shadow/duplicate-cart problems are structural.
None of these needs a cast redesign. All of them need asset/rig/staging
work *around* the approved cast, in the priority order in the register.

Priority key: **P0** = breaks the story beat / first thing a viewer sees;
**P1** = noticeable in most shots, caps entertainment; **P2** = polish.
"Entertainment" vs "minor" is marked per defect: E = hurts the joke/watch,
m = minor/cosmetic.

---

## Root causes (read before the shot tables)

### RC-1 — Hassan has no arms (artwork → rig → every Hassan shot) [P0/E]
`assets/vendor-orange/` has **no arm parts** (manifest + README agree):
the front arm is drawn over the torso and both hands grip the crate, so
arms+crate are baked into `full/body/torso`. In `build_anim.py:draw_char`
Hassan is a special case — `draw_part("body")` only. Consequences, all
visible: his assigned gestures are silently ignored (`fan` E1, `shrug` E3,
`hold` E26, speaking arm-wave everywhere); `reach` (grip/handle) is
explicitly skipped for Hassan; `natural_hand("hassan")` invents a point at
the crate's right edge, so bags "leave his hand" from a hand that is
visibly holding the crate; he holds a crate of mixed fruit in **every**
frame of both videos (125s), including while supposedly fanning himself,
shrugging, whispering, guiding a cart and selling fast. He also has no
leg parts in use: the whole body (feet included) leans/bobs as one piece,
so in the cart-push he slides. **Correction (no redesign):** author
separate Hassan arm parts + a crate-less torso in the exact Director line/
colour style (trace/repair from the approved sheet, owner eye-check as a
repair, not a redesign), make the crate a detachable prop, and remove the
Hassan special cases so gesture/reach/leg code applies to him too.
Until then, stage around it honestly: no fan/shrug/whisper beats for
Hassan, no bag originating from his "hand".

### RC-2 — Expression heads are half-resolution (artwork) [P1/E]
Cast heads are ~394–425px wide; expression heads are 180–202px wide with
`recommended_scale` 1.98–2.19 (manifest). Every speaking/reaction close
shot therefore upscales a head ~2×, then `head_sprite` applies
Sharpness 1.6 + Contrast 1.04, which trades softness for halo/edge bite.
Heads also "touch in source; split at contact neck, may leave a small
flat/notch" (manifest, all expressions). The height cap
(`min(h,745)*0.82 ≈ 611px`) contains but does not fix this; it is why
group shots look simpler/softer than the Director reference, whose cast
is smaller in frame with clean outlines. **Correction:** re-derive
expression heads at cast resolution from the approved sheets (same
drawings, higher-res extraction/repair), drop the sharpening, and keep
heads at or below the size the source supports. Regression: head width
on screen ≤ source width × 1.25.

### RC-3 — Limb cut edges (rig) [P1/E]
Arm/leg parts are the cast stick limbs **cut at the torso silhouette**
(README: "rotating them reveals the cut (no hidden limb invented)";
shoulder stubs truncated; a torso-colour sliver on Amin arm-left).
Rotation is quantised to 3° steps and scale to 0.01, so limbs step
rather than sweep. Both arms draw **over** the torso (no behind-arm), so
point/stop/pat gestures read as hooks/spoons across the belly (S6, E7).
Legs rotate ±16° about the hip with no knee/foot, front-facing while
travelling sideways: feet arc, lift and skate; "planted feet" in the
builder docstring is not what the frames show (walk strip, evidence/04).
**Correction:** extend limb parts under the torso silhouette (hidden
overlap), add a simple two-segment leg or foot-contact constraint,
draw far arm behind torso, remove angle quantisation.

### RC-4 — Props anchored to invented points; fake grip dot (compositing/animation) [P0/E]
Bags/oranges travel between anchors: `("xy",…)` fixed points,
`("hand",…)` = `natural_hand` (a searched/invented hang point, not the
drawn hand), `("mouth",…)`. A skin-coloured ellipse ("grip hand dot",
r=16/12px) is pasted over the knot afterwards. Because `natural_hand`
sits at `ground − 0.27·height` and the bag sprite is 215–270px wide
(~222–278px tall) hanging *below* its grip, **the bag bottom reaches or
passes the ground** in S7/S8/S9/E16/E22/E23/E24 — it stands on the
pavement like a lantern while supposedly held. The bag itself is a
code-drawn prop (flat-bottom polygon, clipped oranges, handle loop +
knot ellipse) in a different finish from the cast; Souad's own shopping
bag is the extracted asset with **handle stubs** either side of the
removed hand, pasted at `hand − 46% width`, so it floats off her hand
(S4/S5). The crate asset has a notch bottom-left, a hand sliver at the
right edge, a dark arm sliver behind the fruit and orange body patches
between slats (README/manifest) — visible whenever Hassan is large.
**Correction:** anchor props to the actual rendered hand position
(`hand_pos` of the reaching arm), size the bag so it hangs at knee
height, delete the grip dot, repair bag/crate fragments in the asset.

### RC-5 — Photographic plates with baked cart, no doorway (staging/compositing) [P0/E]
All three plates have the orange cart baked in at three different scales
(wide: small/distant centre; medium: huge foreground right; close:
foreground). Characters are then placed at ground y≈1485–1680 with
near-constant height regardless of depth, so: in wide shots Hassan sells
metres from his cart (S1/E1); in medium shots the cart's oranges are at
head height and the cart is in a different perspective plane from the
cast (S2/S3/E2); when a drawn cart is added on a patched plate, the
patch (flipped pavement clone, feathered polygon) leaves seams and the
hanout's produce crates still read as a second cart (E12–E24). Taher's
doorway does not exist in any plate: `with_door` clones a facade
rectangle over the fence/low wall, draws a flat-gradient interior, jamb
polygons, a teal leaf covering only the left third, and a stone step
polygon. Seams: vertical facade edge, tan patch above the door,
horizontal wall seam behind Hassan, fence stubs + floating step in the
wide plate (E10/E11). Door height (745→1510 = 765px) vs Taher
(~525px on screen) leaves a huge lintel gap; his feet sit on the step
polygon, not the pavement. `medium_flip` (E6/E25/E26) mirrors the whole
hanout — geography, shelf goods and cart side flip, Taher teleports out
of his doorway to the fence. Contact shadows are one blurred ellipse
sprite (directional tail) that does not match plate sun direction and is
often invisible on sunlit pavement; the blue shade overlay is pasted
**after** characters/cart, tinting faces and cutting a blurred polygon
edge across the action. Queue extras are code-drawn back-view figures
(merged head+body trapezoid on the blue hijab extra, black cap-strap
reading as sunglasses from behind on the kid, small bags between their
legs) and are **smaller than the cast despite standing in front**
(h 440–515 at ground 1645–1680 vs cast ~525–611 behind them) — they
read as children, and the queue never visually fills the doorway.
**Correction:** clean plates (cart/doorway properly inpainted or
re-generated empty, one consistent geography, no flip), a ground-plane
scale rule (height ∝ depth), extras at cast scale/quality or fewer,
shadows/shade integrated under characters with plate-matched direction.

### RC-6 — One shot per line; frozen listeners; envelope mouth (animation/editing) [P1/E]
Shot list = dialogue list: 9 shots/25s, 27 shots/100s, hard cut on nearly
every line, same street angle, scale changes only. Entrances run in the
first 40% of the shot then freeze; positions/flips/expressions teleport
between cuts. Listeners keep their original Director head untouched —
including wide-open shocked/happy mouths held for a whole line — with
only bob/nod/head-turn (no blink, no pupil shift, despite the docstring;
there is no blink code). The speaker's mouth is a drawn ellipse/pieslice
whose openness is the audio RMS envelope quantised to 4 levels
(`round(o*3)/3`): it flaps on loudness, not phonemes, and happy/shocked
mouths are large red shapes that dominate the face. Captions are the
full SRT phrase (honest, no invented word times — keep), but
`caption_sprite` strips `!`, `.`, `...`, and the pill sits over
feet/bags in group shots. No ambience/music/SFX at all: only dialogue
with 0.37–0.58s measured silence between lines, so action gaps
(cart push, queue forming) play in near-silence and the push is talked
over rather than heard. **Correction:** reaction cutaways/inserts,
listener blink + mouth-closed variants, finer mouth levels (ElevenLabs
timing later), caption safe-area above feet, ambience/SFX bed (cart
wheels, street) under dialogue — editing, not cast, work.

---

## Scene 25s — «كلشي تخلّص بلا فلوس» shot by shot

Evidence: `evidence/01-scene25-shot-mids.jpg`, crops in `03`, walk `04`,
mouth `05`. S = shot in `build_anim.scene_shots()`.

| Shot | Time | What is wrong (evidence) | Why / origin | Correction | Pri |
|---|---|---|---|---|---|
| S1 | 0.00–3.09 | Hassan stands far left of the small distant baked cart, holding his crate, greeting Amin who walks in front-facing/sideways, feet skating, arms on hips while walking. Hassan's mouth flaps (drawn happy mouth) while Amin holds a frozen grin. | Wide plate cart baked distant (RC-5); Hassan baked arms (RC-1); leg rotation, no foot contact (RC-3); frozen listener (RC-6). | Stage Hassan at his cart or use clean wide plate + drawn cart at cast scale; walk cycle with foot contact; listener blink/mouth variant. | P1/E |
| S2 | 3.09–6.50 | Medium plate cart looms foreground-right, oranges at Amin's head height; Amin "pats pockets" = both stick arms flapping across his striped belly (cut edges at shoulders); Hassan neutral listener, crate in hands, staring past Amin. Heads nearly touch. | Plate perspective vs cast plane (RC-5); limb cuts + both arms over torso (RC-3); no eye-line pupils (RC-6). | Cart on cast plane or smaller plate crop; pat gesture with hands to pocket height, far arm behind torso; head spacing ≥ 40px. | P1/E |
| S3 | 6.50–9.16 | The offered bag floats at chest height covering Amin's torso, gripped by nobody; Hassan still holds crate + now a second fruit container exists; Amin shocked listener mouth wide open for Hassan's whole line. Bag is code-drawn, flat-bottomed, different finish. | Bag anchored `("xy",545,1215)` fixed point, no grip (RC-4); Hassan cannot hand over (RC-1); frozen shocked listener (RC-6). | Bag in Hassan's (repaired) hand or resting visibly on cart with contact shadow; Amin reaction starts closed, opens on beat. | **P0/E** |
| S4 | 9.16–12.48 | Souad steps in angry, stop gesture = one bent stick arm; her shopping bag floats off her left hand at knee height, handle stubs visible; Hassan+Amin both frozen shocked, mouths open, identical reaction. | Bag paste offset + handle stubs (RC-4); expression reuse, frozen listeners (RC-6); arm cut (RC-3). | Anchor bag handle to hand, repair stubs; differentiate reactions (one shocked, one turning). | P1/E |
| S5 | 12.48–15.24 | Four-head row across frame, heads touching/overlapping; Taher half behind the pole at frame-left, point arm reaching into Hassan's face; Souad suspicious, Amin shocked — three frozen listener mouths while Taher speaks. Debt-chain pointing (script: point at each person as named) does not happen. | Group spacing + wide plate pole (RC-5); point gesture fixed angle, no target IK (RC-3); RC-6. | Stage Taher clear of pole, point IK to named person per phrase; widen spacing / smaller cast. | **P0/E** (story beat) |
| S6 | 15.24–18.03 | Amin delighted point = hook arm across belly; Taher suspicious, arm dangling over baked cart, oranges merging with his head silhouette; cart again foreground plane. | RC-3, RC-5. | Point with straight arm to Taher; move Taher clear of cart or cart to cast plane. | P1/E |
| S7 | 18.03–20.30 | Exchange insert that is not an insert: same medium framing; bag travels cart-top → Amin and ends **standing on the pavement** between their feet, grip dot on knot, Amin's actual hand not on it; Hassan (giver) never touches it, crate in both hands. | `natural_hand` hang point + bag height → ground contact (RC-4); Hassan no reach (RC-1); no camera insert (RC-6). | True insert or waist-height hand-to-hand with bag bottom ≥ 120px above ground; delete grip dot. | **P0/E** |
| S8 | 20.30–21.90 | Group laugh: all four bounce in near-sync (abs(sin) bob), bag still on ground in front of Amin, Taher shocked while others laugh, heads touching Amin/Souad. Same caption as S7 (line split across two shots). | Bounce system (RC-6); RC-4; editing split. | Offset bounce phase/amplitude per character; bag held; Taher joins laugh or cutaway. | P2/m |
| S9 | 21.90–25.00 | Payoff: Souad's plucked orange ends low by her hip, bag on ground, Amin shocked shrug (arms barely move), Souad does not walk off (x 920→950 only) though script says she leaves with it; final hold is four frozen faces + caption over feet/bag. | Prop anchors (RC-4); staging vs script (RC-5/6); caption safe area. | Orange raised/tossed, Souad exits frame, Amin shrug readable, caption clear of props. | P1/E |

Scene summary: joke reads, cast charming wide; every contact beat
(offer, exchange, pluck) is faked by anchors/dots, and Hassan never
participates physically. Fix RC-1/RC-4 first; S3/S5/S7 are the P0s.

## Episode 100s — «الظل ما كيتباعش» shot by shot

Evidence: `evidence/02-episode100-shot-mids.jpg`, crops `03`, cart `06`,
exchange `07`, queue entry `08`. E = shot in `episode_shots()` (E10/E11 =
the two cart-push shots; queue template = E13–E15, E17–E20, E22, E23, E27).

| Shot | Time | What is wrong | Why / origin | Correction | Pri |
|---|---|---|---|---|---|
| E1 | 0.00–4.80 | "Fanning himself with price sign" (script): Hassan stands sad, crate in both hands, no fan, no sign, far from distant cart, in full sun with no heat read (no sweat/shade contrast). | Gesture ignored for Hassan (RC-1); wide plate (RC-5). | Repaired Hassan arm + sign prop, or restage beat he can perform; heat cues in plate/shade. | **P0/E** |
| E2 | 4.80–8.69 | Amin walks in, hot orange drops from invented hand point to pavement (arc −30) and vanishes next shot; Hassan sad frozen; cart foreground plane. | Prop anchor + continuity (RC-4/6); RC-5. | Orange from visible hand, bounce/roll, persist or clear on cut. | P1/E |
| E3 | 8.69–12.07 | Hassan "shrugs" — no shrug (baked arms); Amin suspicious frozen; empty street claim but hanout/cart fill frame. | RC-1, RC-5. | As E1; wider/emptier staging for "no customers". | P1/E |
| E4 | 12.07–16.25 | Doorway appears (pasted facade, teal leaf, step) next to the open hanout entrance — two doors, unclear which is Taher's house; Taher inside doorway, Hassan/Souad in front, baked cart cropped right; Souad point arm toward shade that is not visibly shadier (shade overlay tints everyone blue-grey). | `with_door` clone + shade overlay after cast (RC-5). | One geography: house door distinct from hanout, shade band visible on ground, overlay under cast. | **P0/E** |
| E5 | 16.25–20.35 | Taher prices shade from doorway, point arm long across Hassan's cap; Hassan shocked frozen, Souad suspicious frozen; door lintel gap huge above Taher. | RC-3/5/6. | Point IK, door scaled to Taher, listener reactions. | P1/E |
| E6 | 20.35–23.59 | **Mirrored plate** (`medium_flip`): hanout/cart/geography flip, Taher now at fence right, out of his doorway/shade, Hassan centre; continuity of place breaks. | Flip as fake reverse angle (RC-5/6). | Real reverse plate or stay on same geography; never mirror. | **P0/E** |
| E7 | 23.59–27.49 | Taher happy point into Hassan; Hassan angry listener (mouth arc) holding crate; baked cart behind Hassan merges with his silhouette. | RC-1/3/5. | Spacing, cart plane, Hassan reaction arm. | P1/E |
| E8 | 27.49–31.39 | Souad negotiates between them, stop gesture; Taher/Hassan frozen; doorway seam + wall seam behind Hassan visible. | RC-5/6. | Seam repair in plate; reactions. | P2/m |
| E9 | 31.39–34.70 | Taher warning point; same framing as E8 (monotony begins); Hassan happy frozen grin. | One-shot-per-line (RC-6). | Cutaway/insert variety. | P2/m |
| E10 | 34.70–39.50 | Cart push part 1: drawn cart (flipped) centre, Hassan left guiding while holding crate with both hands, sliding (no legs); **Amin's hand does not grip the handle** — he pushes the cart body at the right end while the handle protrudes at Hassan's (left) end, so pusher/puller are reversed; cart in sun, shade overlay darkens left/door, destination shade not readable; wide-plate doorway patch = hard rectangle, fence stubs, floating step. Silence 34.70–35.87 then Amin talks while "pushing". | Cart handle anchor `px+0.46w, py−315` vs Amin placement/IK clamp ±122° (RC-3/4); Hassan slide (RC-1); patched wide plate (RC-5); audio gap (RC-6). | Hand-on-handle contact for whole travel (test: ≤20px), Hassan legs/lean into push or clear guide pose, readable shade destination, plate repair. | **P0/E** |
| E11 | 39.50–42.88 | Push part 2: same framing, Amin shocked frozen while Hassan speaks; cart stops short of doorway; oranges do not wobble (only whole-cart 2.5px sine). | RC-6; prop animation minimal. | Orange wobble/secondary motion; Amin effort face. | P1/E |
| E12 | 42.88–47.62 | Cut to medium: cart teleports (440→585, width 505→470, flip→unflip, wide→medium plate); queue extras enter from right **through** Souad/Hassan, blue extra covers Souad; extras smaller than cast, bags between legs, kid's cap strap = sunglasses; Taher shocked in door. | Continuity + extras rig/scale (RC-5); entrance paths (RC-6). | Match cart position/orientation across cut; extras enter clear paths at cast scale. | **P0/E** |
| E13 | 47.62–51.70 | Queue template established: Taher trapped (reads), but extras are two small backs centre-low, doorway mostly empty above them; Hassan sells at right holding crate, no customer interaction. | Extras scale/quality (RC-5); RC-1. | Extras fill doorway width at cast scale; Hassan hands bag/money. | P1/E |
| E14 | 51.70–56.03 | "Bags flying": one bag arcs from Hassan's invented hand to fixed point (575,1285) — **to nobody**, ends mid-air over extras; Taher angry frozen. | Anchor `("xy",575,1285)` (RC-4). | Bag to an extra's raised hand; second bag/money beat. | **P0/E** |
| E15 | 56.03–60.17 | Souad "joins queue" but stands right of Hassan facing camera, not in queue; extras unchanged; Hassan happy frozen. | Staging (RC-5/6). | Souad in queue line, back/three-quarter, basket out. | P1/E |
| E16 | 60.17–63.81 | Insert that is not close: bag Hassan→Souad ends on pavement between them; grip code bug — anchor `("hand","souad","left")` but `grip_to=("souad","right")`, so reaching arm and grip dot disagree; Souad's own bag hidden, Hassan crate + bag duplicate. | RC-4 + code bug. | Fix grip side, bag at waist, true insert framing. | **P0/E** |
| E17 | 63.81–66.66 | Taher taxes queue: point arm hidden behind extra/cart; Hassan shocked frozen; extras static. | Occlusion staging (RC-5). | Taher arm clear over extras; extras react. | P1/E |
| E18 | 66.66–70.49 | Souad shuts it down (angry, stop); queue does not nod (script) — extras have no reaction system; Taher sad frozen. | Extras rig (RC-5/6). | Extra nod/bob reaction; Taher deflate. | P2/m |
| E19 | 70.49–73.55 | Taher wants out: same queue framing, sad; Hassan neutral frozen; no squeeze attempt. | RC-6 monotony; no action staging. | Taher squeezes between extras (comedy action). | P1/E |
| E20 | 73.55–77.53 | Amin reassures: Amin/Hassan heads touch/overlap centre-right, Amin grin frozen-adjacent; extras reduced to one (continuity: second extra vanished). | Spacing; extras count change in queue template when amin/souad present. | Spacing; keep extras consistent or exit them visibly. | P1/E |
| E21 | 77.53–80.61 | Taher deadpan: blue extra back dominates centre foreground, cart behind her; Taher sad small in door; Amin happy frozen. | Foreground extra scale/placement (RC-5). | Extra offset; Taher/Amin two-shot clear. | P2/m |
| E22 | 80.61–83.80 | Exchange: bag arcs over queue (arc 235) but at mid-shot is low by extras' legs; grip dot + invented hands both ends; Hassan giver holds crate throughout. | RC-4/1. | Hand-to-hand over queue with visible grips, bag never below waist. | **P0/E** |
| E23 | 83.80–87.13 | Taher eats: tiny bitten orange at mouth corner, bag on ground by extras, other hand nowhere near bag; sad expression while eating payoff. | Mouth anchor + bag hang (RC-4); expression choice. | Orange in hand to mouth, bag in other hand at knee, content expression. | P1/E |
| E24 | 87.13–90.54 | Souad payoff: four-head row right, heads overlapping, bag on ground cropped at frame edge, Souad barely moves (925→965) instead of walking off; Taher sad isolated left. | Staging/continuity (RC-5/6); RC-4. | Souad exits with bag held; group spacing. | P1/E |
| E25 | 90.54–93.03 | Mirrored plate again: cart huge cropped left, Amin/Hassan heads touching, Hassan shocked frozen while Amin asks about wind. | RC-5 flip; spacing. | Same-geography two-shot. | P1/E |
| E26 | 93.03–96.46 | Hassan "whispers": suspicious face, hold gesture ignored (baked arms), normal caption/volume read; Amin happy frozen. | RC-1; audio staging not audited (listening limit). | Hassan hand-to-mouth whisper pose (repaired arm). | P1/E |
| E27 | 96.46–100.00 | Button: Taher pops up — scale/ground jump (h 600→680, g 1565→1505) reads as growing, point arm over extras; Hassan shocked at right edge; title card «الظل ما كيتباعش» at 99.2s over action; extras' bags between legs in final frame. | Pop implemented as scale change (RC-6); RC-5. | Rise on step with legs/occlusion, constant scale; title after hold. | P1/E |

Episode summary: story and Taher-trapped gag read; the middle
(E13–E23, ~34s) repeats one queue framing with frozen extras, and every
transaction (E14/E16/E22) is anchor-faked. E4/E6/E10/E12 are the P0
geography/contact breaks.

## Cross-cutting checks

- **Cast identity:** preserved in every sampled frame — silhouettes,
  colours, cap/hijab/glasses, no cloned faces, no redesign. Keep.
- **Captions:** RTL shaping/order correct, phrase-level, honest timing;
  punctuation stripping and pill-over-feet are P2. No invented word times.
- **Mouths:** exactly one mouth per face in sampled frames (v2 double-
  mouth fixed); drawn mouth style/size and 4-level envelope flap are P1.
- **Shadows/perspective:** contact shadows faint/wrong direction, shade
  overlay tints cast, ground-plane scale inconsistent (extras, cart,
  doorway). P1, P0 where it breaks the shade story (E4/E10).
- **Audio (signal only):** present, mono, levels sane, no clipping;
  dialogue-only, measured inter-line silences 0.37–0.58s, action gaps
  1.06–1.17s in near-silence. Pronunciation/voices NOT audited (cannot
  listen; ElevenLabs later, TTS alternatives deprioritised per owner).
- **Editing:** hard cut per line, no inserts/reverses that read as such,
  entrances freeze, continuity teleports (cart, extras, orange, bags).
  P1 entertainment: pacing is dialogue-paced, not joke-paced.

## Recommended fix order (no redesign, G0)

1. **Hassan repair pack** (arms, crate-less torso, legs) in Director
   style + remove Hassan special cases. Unblocks E1/E3/E10/E14/E16/E22/E26.
2. **Prop contact system:** anchor to rendered hand, bag sizing/hang,
   delete grip dot, repair bag/crate fragments, fix E16 grip-side bug.
3. **Clean geography:** one plate set, cart removed/doorway real, no
   mirror flip, ground-plane scale rule, extras at cast scale/quality.
4. **Cart-push contact + shade read** (E10/E11) as the proof shot.
5. **Head resolution + listener life** (blink, closed-mouth variants,
   finer mouth), limb overlap/behind-arm, walk foot contact.
6. **Editing pass:** inserts, reaction cutaways, continuity, caption
   safe area, ambience/SFX bed. Then independent re-QA on actual MP4
   frames + owner eye/ear before any scale-up/publish.

Regression tests for each item are in `DEFECT-REGISTER.md`; every fix
must re-render S3/S5/S7 + E4/E6/E10/E12/E14/E16/E22 and pass the
timestamped checks there before the episode is re-rendered whole.
