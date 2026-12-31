# Director contract — creative direction before rendering (2026-12-25)

Source: Dot creative intervention against exact baseline 95e2d78
(owner-supplied handoff, director review + 11s Barber payoff example).
Validated: shot contract tests, focus checks, decoded before/after stills.
Recommendation, not yet fresh-agent validated: specialist contracts below.

## Why existing capability was underused
Barber Queue `draw_actor_spec` applied constant sinusoidal bob + default
blink/head/lean to every actor, clamped hands to estimated shoulder, seated
via squat/feet overrides + painted rail, composited directly into plate with
uniform warm overlay + crop move. It bypassed `CinemaFrame.actor`
(silhouette shadows, directional light wrap, foreground layering),
`p3_acting.composite_block/seated_block/carry_pair`, `grip_motion.Track/
attach_prop/Spring`, discrete expressions in `character_faces/look`.
Cause: episode code written around modules, no shot/event contract forcing
purpose/focus/event frames, no blind silent-motion gate before full render.
Fix is direction + discoverability, not a new engine.

## Mandatory shot contract
Use `dot/shot_contract.py`: `Shot(name,frames,purpose,focus)`,
`Sequence(shots,events)` integer frames, `choice()` discrete expression
holds (no rhythmic cycling), `validate_focus()` actual projected bounds
(not requested target), `alpha_edge()` actual rendered-alpha contour anchor
for non-hand accessories. Evaluate before calling existing renderer.
Numeric focus gate ≠ legibility/artistic proof.

## Specialist contracts
1. Story/editor: 1-sentence conflict, viewer question, plant/reversal/
   payoff, beat timings, silence, remove redundant exposition. Shot purpose
   = observable viewer inference, not "cinematic".
2. Actor director: intention/obstacle/polarity per beat, blocking, eyeline
   targets, anticipation + settle; never rhythmic expression cycling all
   actors. 24fps hold/transition keys, 1–2s motion proof of physical moment.
3. Environment/layout: clean native plates + projected anchors, lighting
   direction, foreground occlusion plan. Camera only when discovery/action
   changes. Reuse set if it can tell story.
4. Character/prop: contact point in actual rendered output; owner
   transitions exact frames; detached object inherits frozen transform;
   held prop actual palm + restamp; alpha-edge only when suitable.
5. Cinematography/art: wide geography, medium action, true detail insert
   for payoff; subject scale + safe region; phone-size test; portrait
   re-blocked around protagonist, exclude group rather than crowd.
6. QA/editor: blind-read silent motion proof before dialogue/caption,
   record what happened/why; ambiguous → reblock before full render;
   rerender only affected ranges; bounded workers, no simultaneous heavy
   render+metrics.

## Acceptance
Fresh agent, new situation, 15–30s native H + independently composed V,
reviewer explains gag without captions, exact-frame receipt. Technical
tests alone fail. Remaining limits: no full side/back cast, cloth physics,
true plate reflection, seated deformation, phoneme lip-sync.

## Voice-first acting and editorial covers (Halwa Wahda, 2026-12-25)

The owner-approved visual direction is now illustrated and story-led, not
a screenshot. The editable example, both native 33s cuts, decoded-motion
receipts and original stem timing are in the shared private Houma handoff;
Obsidian is the canonical creative knowledge. Do not copy the example's
episode-specific shot layout or substitute a different character identity.

- Start with exact stem bytes, hash, measured start and duration, and
  explicit picture-end/hold. Replacing a take invalidates its cues.
  Use `packages/voice/voice_dynamics.py` to generate per-frame measured
  RMS activity. Map its 0..1 level to `Pose.mouth`; the expression rig
  quantizes it to 0..8. This is broad mouth aperture, **not** word or
  phoneme alignment. Do not invent viseme timings. Keep true alignment,
  owner/native-language listening, and per-stem commercial rights separate.
- Use actual pose/prop contact and material lighting before compositing.
  Macro insert hands need a matching arm and believable scale, not a
  detached oversized sprite. `dot/insert_contact.py` transforms the
  cuff around the existing fingertip anchor, with mirroring and angle;
  draw the connected forearm before the hand sprite. Default silhouette
  is Houma's thin brown limb; use a style-specific arm for other casts.
  Inspect decoded approach, contact, pressure, release and aftermath.
- Use asymmetric expressions and motivated shot changes. An episode is
  a standalone joke with cumulative relationship callbacks. The
  neighbourhood is a home base, not a geographical constraint: expand
  to ordinary Moroccan school, football, social and family situations
  when the story calls for them. Do not assume every character attends
  each episode.
- For editorial cover art, author a separate illustration with one
  clear visual clue, contrasting character emotions, foreground depth,
  selective warm/cool lighting, and a 320px/160px phone-size proof.
  Text optional; never obscure the clue, copy a reference composition,
  or use a deceptive oversized detached hand. Title and artwork must
  promise the same joke.
- The Halwa intervention produced independently composed 1920x1080 and
  1080x1920 masters from the exact source base, with 792 decoded frames
  each, owner-liked cover and perceived sync. This is evidence of one
  successful intervention, not proof of universal lip-sync, fresh-agent
  independence, native-language pronunciation, or publication rights.
  Future episodes must pass a new blind creative and technical review.
