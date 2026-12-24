# Houma — Independent QA Excellence

Date: 2026-12-24. Independent QA (not builder self-check).
Primary render judged: `production/out/ep2-720x1280.mp4`
(149.9s, 720×1280, 30fps, H.264+AAC). Also inspected:
`production/out/phasec-720x1280.mp4` (41.4s), before/after video+sheet,
production thumbnails, branding thumbnails/identity, `baseline/`
(100s episode), `AUDIT.md`, `DEFECT-REGISTER.md` (H-01…H-24),
`story/SCRIPT-EP2.md`, `production/lines.py`, SRT/timing, SELF-CHECK.

Evidence extracted by QA from the actual MP4s (not builder stills):
`qa-evidence/01-ep2-every5s.jpg`, `02-phasec-every3s.jpg`,
`03-baseline-every10s.jpg`, `04-beforeafter-every3s.jpg`,
`05-opening-0-6s-2fps.jpg`, `06-souad-entrance-13-17s-3fps.jpg`,
`07-mouth-hassan-50-55s.jpg`, `08-montage-72-87s-1fps.jpg`,
`09-jingle-payoff-118-130s.jpg`, `10-thumbnails-180px-wide.jpg`.

## Listening limitation — read first

**QA cannot listen. Voice quality, Darija pronunciation, comic delivery,
music/SFX quality and true lip-sync are UNVERIFIED.** Audio rows below are
signal/timing only: EP2 integrated −16.8 LUFS, true peak −1.3 dB,
mean −20.7 dB, no silence >0.8s at −45 dB (ambience bed present);
Phase C −16.7 LUFS / −1.4 dB. Baseline was −21.2 LUFS, so level health
improved. That says nothing about whether a single Darija word is
pronounced correctly. Owner ear is a hard gate. Temporary built-in TTS
stems are placeholders; script §6 says commercial rights are not cleared
for them — **do not publish with these voices.**

## Verdict

**Internal proof: PASS. Publishable excellence: FAIL.**
**Technical execution ≈ 5/10. Artistic potential (cast + script) ≈ 7.5/10.
Rendered entertainment 5.5/10 — not an average; the low object-interaction,
lip-sync, compositing and montage scores cap it regardless of script quality.**

This is a real improvement over baseline and a watchable proof that the
Director cast can carry a story. It is not yet a professional episode a
cold viewer would finish and share. The script is better than the render:
almost every joke that needs a prop, a reaction, or a silent visual beat
lands weaker on screen than on paper.

## Scores — 17 dimensions /10

| # | Dimension | Score | Evidence | Limitation / what caps it |
|---|---|---|---|---|
| 1 | Character design & consistency | 6 | Colour anchors read instantly every shot (Amin red cap/teal stripes, Souad magenta hijab/yellow, Hassan orange/navy cap, Taher green/glasses); heads sharp vs baseline half-res heads (H-03 fixed) | Hassan has **no moustache/apron/pencil** in-episode (bible+branding have moustache); Amin wears **no pyjama bottoms/slippers** though the joke is «واقف بالبيجامة»; cap is solid red, not striped; cap-off hair is a scribble (2:10); Taher head/glasses scale drifts |
| 2 | Appeal & personality | 7 | Cast is charming and distinct at thumbnail size; personalities are clear in dialogue (Souad dry, Hassan merchant, Taher system, Amin dignity) | Visual acting is thinner than written personality; listeners often blank, so personality pauses between lines |
| 3 | Body animation | 4.5 | Hassan now has free arms/legs (H-01/H-02 class fixed); Souad entrance legs alternate, bag carried (0:13–0:17 strip); gestures exist per line | Front-facing shuffle walk, stick limbs, tiny legs under huge heads; entrances slide in cropped from frame edge; long static holds; gestures clamp at reach; no weight/contact feel |
| 4 | Facial animation | 5 | Expression set readable (shocked/sad/suspicious/deadpan); listeners closed-mouth vs baseline frozen open mouths (H-21 improved) | Dot eyes / closed arcs dominate; shocked/happy mouths are huge red ovals; blink/gaze too subtle to read at 720p mobile; quiet beat (1:45) faces do not carry the emotion the line needs |
| 5 | Lip-sync & dialogue sync | 3.5 provisional | Mouth opens during speaker lines (mouth strip 0:50–0:55); caption/SRT timing aligns with line starts; 47 lines, gaps mostly 0.2–0.5s, callbacks tight | **Cannot listen — sync unverified.** Mouth is RMS-envelope flap, not phonemes (builder admits); openness ≠ speech shape; score capped until owner ear + phoneme pass |
| 6 | Object interaction | 3.5 | Bag grips improved: Amin black bag and Souad white bag hang from hands, above ground, no grip dot (H-08/H-11 largely fixed); drawer held two-handed | Same defect class survives on new props: envelope floats beside Taher (1:05, 1:10), notebook floats (1:30, 2:15, 2:25), phone floats over Amin's face (2:20), key dangles across Amin's cheek/mouth at payoff (2:10), tea tray behind head (1:58). Inserts are code-drawn in another cartoon's finish: giant floating cap (0:00–0:02, 2:05), giant palm, scribble keys in drawer (0:55), blue-slab mailbox (1:15), rectangle chairs (1:25), grey-blob cat/pigeon |
| 7 | Environment | 6.5 | Clean plates, real doorway, no duplicate cart, no mirrored plate (H-15/H-16/H-17 fixed); beige derb/hanout reads Moroccan and warm | Street is empty and pristine; geography jumps between door/street/hanout plates; insert backgrounds (drawer, mailbox) collapse to flat brown/blue; no neighbours/extras to make it a houma |
| 8 | Lighting & compositing | 4.5 | Contact shadows exist; no blue shade tint on faces; heads no longer sharpened/haloed | Flat saturated cut-outs on photoreal plates with strong tree/building shadows — cast shadow is a faint ellipse, characters float; no colour/rim integration; this mismatch is visible in every frame |
| 9 | Cinematography | 4.5 | Varied plates/framing vs baseline one-shot-per-line; close two-shots for quiet beat; inserts attempted | Top half of frame is empty buildings in group shots, cast small in lower third (2:00, 2:15); close-ups crop heads at edges; final group crowded/cropped (2:25, Hassan+Amin cut, Taher oversized); inserts break scale/language |
| 10 | Storytelling | 6.5 rendered (script 8) | Clear plant→escalation→quiet beat→jingle payoff; callbacks عاوتاني / الدفتر ما كيكدبش / بالضبط; dramatic irony of cap key is intentional | Render simplifies scripted beats: opening plant is an abstract floating cap, not a hand tucking key into lining; silent montage (1:12–1:26) drops brooms-fall, letters catch/sort, key-whisper — becomes static envelope/mailbox/close-up holds; final sticker/cat-on-step/chair image is a crowded group, label unreadable |
| 11 | Humour & emotion | 6 | Written jokes are genuinely Darija-houma funny; escalation logic (each helper fails in character) works; quiet line is well placed | Visual punchlines under-delivered: drawer reveal is scribble, blank label is a floating envelope, reactions blank; emotion beat needs face/voice QA cannot verify |
| 12 | Darija authenticity | 7.5 written only | Natural spoken lines: تسد عليا الباب، عاوتاني؟، كتفكر بالزبل في يدك؟، كاسكيطتو، الكريدي، الدفتر ما كيكدبش; conceived in Darija, not translated MSA | **Spoken Darija UNVERIFIED (cannot listen).** A few lines lean written (طلب المساعدة ماشي عيب…، المشكل في النظام). TTS may mispronounce — owner ear decides, this score is text-only |
| 13 | Voice | 4 provisional, gate FAIL | Four distinct placeholder stems, per-line modular, timing contract for ElevenLabs swap; levels healthy (signal only) | **Cannot listen.** Temporary TTS, atempo-processed, commercial rights not cleared per script §6. Not a casting lock. Publish blocker |
| 14 | Sound | 5.5 signal only | −16.8 LUFS / −1.3 dB TP, no dead silence >0.8s, ambience/SFX/music bed exists (H-24 improved vs baseline dialogue-only) | **Cannot listen** — mix, jingle, click, tea, montage music quality all unverified; 96 kHz AAC is wasteful; scripted silences (drawer/label/palm) may be filled by bed — check by ear |
| 15 | Editing | 5 | 149.9s in target range; dialogue pacing tight; Phase C 41.4s in 30–45s target | Montage drags ~14s with static holds; still largely one shot per line; **Phase C repeats Souad's line (0:21) and its «Jingle» title card renders tofu □□□□ (0:33)**; before/after sheet+video subcaptions are tofu boxes — proof material that looks broken |
| 16 | Branding & thumbnail | 6 | Branding set is strong: identity sheet clean, landscape thumbs A/B/C big faces + pill text readable at 320×180, honest (no spoiler, no exact «40») | **Two competing thumbnail systems conflict:** production vertical thumbs use «40 مفتاح؟!» (branding explicitly rejected exact number) and «المفتاح فين؟» key-from-cap spoiler (branding held it); yellow outline text over busy photo, faces smaller/cropped, thumb2 empty brown middle + unrelated cat. Pick one system — branding A |
| 17 | Overall entertainment | 5.5 | A cold viewer can follow it, cast+script charm, real improvement over baseline | Prop/insert crudeness, blank reactions, montage drag and unverified voice stop it being shareable/professional. Not an average of rows above |

## Gates

| Gate | Result | Why |
|---|---|---|
| Identity | **FAIL (major)** | Pyjama joke not visualised; Hassan moustache/apron missing; striped cap not striped. Cast anchors pass, story identity does not |
| Interactions | **FAIL (major)** | Envelope/notebook/phone/key-to-face floating; inserts crude. Bag/drawer pass |
| Distracting captions | PASS with note | Phrase RTL pills, punctuation kept, clear of feet/props in sampled frames; font small at mobile, two-line pills on long lines; … rendered as ... |
| Rights | **FAIL (major)** | Temporary TTS not commercially cleared (script §6); font licence GAP noted in branding/IDENTITY.md; generated plates/assets provenance in manifests, no licence audit in QA scope |
| Voice/Darija ear | **BLOCKED** | QA cannot listen; owner ear mandatory |
| Baseline regression | PASS | H-01/H-02/H-03/H-08/H-11/H-15/H-16/H-17 visibly fixed; H-14 cart not proven (no cart in EP2 — builder honest); H-06/H-07/H-13/H-20/H-21/H-22/H-23 partially remain in new form |

## Baseline → EP2 (honest before/after)

Real gains: Hassan free arms/legs, sharp heads, real doorway, one
geography, bag grips, closed-mouth listeners, audio bed + healthier
loudness (−21.2 → −16.8 LUFS), captions no longer giant two-line blocks,
varied framing. The before/after sheet's six claims are mostly true in
frames — but its tofu subcaptions and the eye-contact crop (key across
Amin's face) undermine the proof. Fix proof material before showing it
as excellence evidence.

New/remaining defects are not baseline defects repeated; they are the
same classes (floating props H-09, code-drawn prop finish H-13, weak
shadows H-20, envelope mouth H-22) applied to EP2's new props. The
system fixed the old shots; it has not yet generalised to any prop.

## Fix recommendations — prioritised

### P0 — before any publish/scale decision
1. **Owner ear pass** on EP2+Phase C: Darija pronunciation per line,
   voice casting, jingle/click/tea audibility, scripted silences.
   Then ElevenLabs (selected provider) stems into same filenames;
   clear commercial rights. No publish on temporary TTS.
2. **Prop-contact system generalisation:** every prop (envelope,
   notebook, phone, tea, key) anchored to rendered grip hand, hand
   redrawn over prop, assert in code. Regression frames: 1:05, 1:10,
   1:30, 2:10, 2:20 — no floating prop, key in palm not on face.
3. **Identity repair (no redesign):** Amin pyjama bottoms+slippers
   variant, Hassan moustache (+apron/pencil if bible-locked), striped
   cap or script/bible text corrected to match. Owner eye-check.
4. **Insert redraw in cast finish:** cap plant, palm/key, drawer keys,
   mailbox, chairs, cat — same outline weight/palette as cast, or
   restage as in-scene action (hand tucks key into cap on head).
5. **Fix tofu:** Phase C «Jingle» title (Arabic-only or font with Latin),
   before/after subcaptions. Regression: extract title frames, zero □.
6. **One thumbnail system:** adopt branding A «تسد عليا!» + title 1;
   retire/redo production thumbs (no exact 40, no spoiler) or get
   explicit owner override recorded.

### P1 — caps entertainment
7. Montage rebuild to script beats (brooms, letters, double-try/whisper,
   chairs multiply) or cut montage to ~8s; no static insert >2s.
8. Reaction acting: differentiated listener reactions on joke beats,
   gaze to speaker, quiet-beat close-up held with micro-expression;
   mouth shapes per expression, smaller shocked mouth, phoneme timing
   when final voices land.
9. Compositing integration: directional cast shadows matching plate sun,
   slight colour/rim match, ground contact under every foot/prop.
10. Cinematography pass: cast larger in frame, less empty headroom,
    no cropped heads in group/final, final sticker image readable.
11. Walk/entrance polish: side-ish walk with arm swing and planted foot
    readable at 720p; entrances not cropped slides.

### P2 — polish
12. Caption size up for mobile; … glyph; 48 kHz audio; font licence
    audit; cat/pigeon in cast finish; label «المفتاح الاحتياطي» readable
    in final frame; Phase C repeat-line labelled as proof or removed
    for standalone use.

## What QA did not verify

Listening (voice, Darija pronunciation, delivery, music/SFX mix,
lip-sync by ear), 1080 master frame-by-frame (720 judged, same edit),
licence texts, economics, channel/metadata readiness. Scores 5/12/13/14
are provisional/capped for exactly this reason and must be re-scored
after owner ear.
