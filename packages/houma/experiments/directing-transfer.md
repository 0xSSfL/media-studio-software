# Directing methodology transfer — 2.5D skill → Houma / GPI (Darija)

Date: 2026-12-24. Static analysis only. No external code executed, no Emu MP4 downloaded or processed.

## Evidence base and its limits (read first)

| Source | Status |
|---|---|
| `skill/2-5d-skill/SKILL.md`, `references/directing.md`, `references/engine.md`, `LICENSE` (local copy) | **Read in full.** |
| Upstream Emu model text via `gh api` plain read: `paullabs/historias-em-codigo` → `skills/historias-em-codigo/modelos/emus/{roteiro.tsv, plano.hpp, som/legendas.tsv}` + repo `LICENSE` | **Read.** Text/code only. |
| Owner-supplied Emu video (owner: 720×1280, 30fps, ~48s) | **NOT located** in `~/workspace/user/` (only a zip is present) and **NOT watched**. Deliberately not downloaded/processed (execution-risk instruction). |
| Site https://2-5d-skill.pages.dev/ | Advertises **1080** (per parent brief; SKILL.md says 1080×1920). Not independently fetched in this pass. |

**Inference labelling:** everything below about the Emu film's shot grammar is **inferred from the model text** (script, camera plan, caption timings), **not from watching it**. Where a claim comes from `directing.md`/`SKILL.md` it is a stated rule; where it comes from `plano.hpp` comments/keys it is labelled *(inferred)*.

**Version discrepancy — GAP:** the upstream model now in the repo is a **C++ engine** (`plano.hpp`, `historia.cpp`, `personagens.hpp`), while the local skill's `engine.md` describes an older **Python/Blender** engine (`plano.py`, `cena2d.py`, `mundo.py`). The model timeline is **1200 frames @30fps = 40.0s**, 8 scenes; the owner-supplied file is reported ~48s at 720×1280. These are probably different renders/versions. Do not treat model timings as the supplied file's timings. Which version Houma would adopt is an open decision for the parent/owner — this doc transfers *directing method*, which is engine-independent.

**Licence (both copies agree):** free to use including monetized/client videos; study/modify/share free **with credit to github.com/paullabs**; may not sell as product/course/skill/plugin/template; notice must stay. Archivo Black font is SIL OFL 1.1. Credit obligation applies to any Houma output built on it.

---

## 1. The method in one paragraph

Voice first, picture second, stills before motion, draft before final. Script ≤90 words, facts checked **before** recording (a wrong number after VO = re-record). One sentence per line in `roteiro.tsv`, exactly as spoken, with a separate spoken-form column (e.g. "1932" written, "mil novecentos e trinta e dois" spoken). Word-start frames are extracted from the recording; every action's key lands **on its word's frame**, with the move starting 4–8 frames earlier so it *finishes* on the word. One idea per scene, 2–5s. Each sentence starts a new picture or camera move. Jokes get their own framing/scene if needed. Stills are proofed at the joke-landing frame (not scene middle), then a cheap every-3rd-frame draft is contact-sheeted with attention to scene changes and **the last second of every scene**, then final render (resumable), then automated QA (size/length/black/frozen/flash/loudness) + human sheet review.

## 2. Emu model — shot grammar inferred from text *(inferred, not watched)*

Script: 9 lines, ~75 words (PT). Structure is a joke ladder: absurd premise → scale → overkill response → "Parecia fácil." (2-word deadpan beat, own line) → two failures → escalation idea → double failure → surrender → scoreboard punchline ("emus um, Austrália zero").

8 scenes (A,B,C,D,K,G,I,J — note skipped letters; `directing.md` warns scene names must not collide with engine helpers S/F/D/E in the Python version):

| Scene | Frames | Dur | Line(s) | Camera grammar *(from plano.hpp comments/keys)* |
|---|---|---|---|---|
| A opening | 0–192 | 6.4s | 1932 premise | Starts tight on binoculars on a crate, tracks along soldier line, rises over them, finds the emu. 6 cam keys, focus 1.0→7.0→3.8 (rack/pull as reveal) |
| B farm | 183–318 | 4.5s | 20k emus/wheat | High wide skim over wheat descending to farmer; focus 13→4.0 |
| C delivery | 309–494 | 6.2s | major/2 guns/10k bullets | Low push-in, side move, high wide, orbit-ish return — one move per listed item *(inferred)* |
| D attack | 486–650 | 5.5s | scatter + jam | Over-the-top, dive, circle the jammed gun; camera shake bursts synced to gunfire (`rajada` 505–566 every 6f + single thump 610) |
| K idea | 641–776 | 4.5s | lightbulb/truck | Close on major (bulb gag), pull wide as truck arrives, gun drops into truck bed; impact shake @738 |
| G chase | 768–956 | 6.3s | emu outruns truck | Side tracking (`segue` follows truck x at 7.4 m/s), shake bursts for firing 858–930 |
| I retreat | 947–1072 | 4.2s | December surrender | Low → rising pull-back, **sunset grade + sun direction change** (only scene with `tons_por`) |
| J scoreboard | 1063–1199 | 4.5s | final score | Push/orbit on scoreboard, small shakes on each score beat (1112, 1152) *(inferred: stamp/impact on "um"/"zero")* |

Grammar patterns worth stealing:

- **Continuous motivated camera, never locked-off:** 4–6 keys per scene; every scene is a move (push, rise, skim, dive, orbit, track, pull-back). No two adjacent scenes start from the same angle (checklist item 7).
- **Reveal by camera, not cut:** opening withholds the emu until the rise-over-soldiers finds it; farm scene descends from landscape to farmer. The joke subject enters via movement.
- **Scene transitions are diegetic wipes:** `EMENDAS` — a 3D object (trunk, wheat, crates, sacks, column, curtain, pole…) passes close to lens at the cut, hiding it; scenes overlap ~9 frames. Transition object is chosen from the set dressing, alternating direction.
- **Shake is punctuation, not texture:** only on gunfire bursts, the gun-drop impact, and score beats. Strength tiny (0.008–0.035).
- **Focus as directing:** focus distance animated per scene (wide scenes start deep/far, tighten on subject). FG objects can blur past.
- **Grade tells time:** single sunset palette swap for retreat; everything else one daylight grade (`SOL`/`TONS` per-scene overridable).
- **Captions are phrase chunks, 1–3 words**, frame-exact from `legendas.tsv` (e.g. `121–143 pra guerra...`, `155–188 pássaros.` — the punch word held ~33f). Numbers stay as digits in captions ("1932,", "20 mil" split as `Vinte/mil/emus`) while spoken form is spelled out in roteiro col. 3.
- **Deadpan beat gets air:** "Parecia fácil." occupies frames 445–497 (~1.7s for 2 words) — pause is the joke. Roteiro col. 1 gives per-line pause values (0.10–0.30).

## 3. Transfer to Houma / GPI Darija production

### 3.1 Voice timing — ElevenLabs, replaceable, phrase-level
- ElevenLabs is the selected provider (owner decision 2026-12-24); treat it as a **replaceable adapter**: script in → audio + timing out, nothing downstream hardcodes ElevenLabs specifics (platform-independence rule).
- **Do not invent word times.** Darija word-level alignment is not reliable enough to fabricate `word@frame` keys. Instead:
  1. Generate VO **per phrase/line** (one sentence per line, as in roteiro), so each phrase has a known start/end from the actual audio file duration + measured silence gaps.
  2. Anchor action keys to **phrase boundaries and measured onsets** (energy onset detection on the real waveform is measurement, not invention), then apply the directing rule: start move 4–8f early, land on the anchor.
  3. If/when a validated Darija aligner exists (fihrIA-ASR is provisional for *understanding* only, synthetic gold — not caption/timing-grade), word anchors can be added behind the same interface. Until then phrase-level is the honest granularity; design jokes to land on phrase-final words, which Darija punchline placement favours anyway.
- Keep the roteiro two-column discipline: caption text (digits, names as read) vs spoken text (numbers spelled as Darija actually says them, e.g. ألفين و…; French loanwords written as pronounced). Fact-check numbers/dates **before** TTS generation — same reason as upstream: wrong number = regenerate + retime everything.
- Captions: 1–3 word chunks is upstream PT practice; for Darija RTL, chunk by **phrase** (breath group), hold punch word longer, keep captions clear of faces (see 3.4). Caption timing from measured phrase spans, subdivided proportionally only within a phrase and labelled as such in QA — never presented as word-exact.

### 3.2 Visual jokes
- One idea per scene; a joke needing its own framing gets its own scene (directing.md). Budget scenes 2–5s; the Emu model actually runs 4.2–6.4s/scene at ~9 scenes/40s — for Houma, let joke density set scene count, not a template.
- Joke ladder structure transfers directly to Houma neighbourhood stories: premise → escalation → deadpan beat (short line, long hold) → failure/escalation → scoreboard-style button. The button can be a diegetic object (scoreboard, chalkboard, shop sign, notebook tally).
- Numbers/years/prices **on objects in scene** (sign, crate, chalkboard) so it reads muted. Houma equivalents: price chalkboard at the hanout, bus number, football score on café TV, date on a wall calendar, dirham amounts on a notebook page. Real bimetallic 10-dirham coin rule still applies if coins appear.
- Visual gag helpers in engine (exclamation mark, dust, confetti, clock, coin, lightbulb-equivalent) — use sparingly as punctuation, same as shake.
- Faces are a named pose set (neutro/feliz/esperto/bravo/susto/medo/duvida/fala/ordem… ≈ neutral/happy/smug/cross/shock/scared/doubt/talking/orders). Transfer: define Houma cast expression sheet as a fixed enum; joke lands = expression change on the anchor frame. Distinct faces per character is already a Houma QA rule (cloned-face repair).

### 3.3 FG / MG / BG layering
- Every shot: something near, something middle, something far (directing.md). In 2.5D this is literal: FG occluder (door frame, hanging laundry, café awning edge, passing neighbour), MG actors, BG painted set (street, rooftops, minaret silhouette, mountains).
- FG layer doubles as transition wipe (emenda): FG object passes lens → cut hidden. Houma wipe objects: door closing, bus passing, laundry sheet, market awning, curtain, palm trunk. Alternate wipe direction; overlap scenes ~9–16f.
- Focus pull between layers directs attention (FG blur → MG sharp). A huge blurred figure = someone in camera path (engine.md error table) — treat as QA defect unless it's the planned wipe.

### 3.4 Readability (phone-size, muted)
- Main character wears a colour absent from background (Yusuf mustard hoodie already satisfies this; keep per-recipe cast colours distinct from set palette).
- Heads clear of top edge; captions around y=1376/1920 (vertical) — keep faces/signs above caption band. Horizontal equivalent in 3.9.
- Checklist per still: (1) makes sense muted at phone size; (2) nothing covers face/sign/joke; (3) lettering whole/readable; (4) hands touch what they hold, feet on ground; (5) subject in focus/bright; (6) eyes visible under hat — low cameras hide them; (7) camera angle differs from previous scene.
- Arabic lettering in-scene: verify shaping/RTL rendering in proof stills before draft — broken shaping is a known vault failure mode; assume engine lettering helper is Latin-first until proven (GAP to test).

### 3.5 Contact (hands/feet/props)
- Hands touch held objects; feet on ground plane (checklist 4). In code terms: hand targets are neck-relative coordinates — contact must be keyed, not hoped for. For Houma: tea glass in hand, notebook held, coin in palm, hand on door handle, football at foot. Proof still at contact frame, not mid-move.
- Ground contact shadows + dust puffs on landing/impact sell weight; jump/crouch/lean are pose params (`pula/ag/fr/inc`), so contact frames are where pose returns to grounded values.

### 3.6 Camera variation
- New picture or camera move every sentence. Adjacent scenes never share start angle. Vary height deliberately: low (heroic/comic), eye-level (dialogue), high (geography/crowd), skim (travel), orbit (reveal/jammed-object gag), tracking side (chase/walk-and-talk), pull-back rising (ending/retreat).
- Camera keys 4–6/scene with eased interpolation; lens varies slightly per key (1050–1330 in model) — subtle zoom inside moves. Shake only as punctuation (impact, slam, score stamp), small strength, short.
- Sun direction + grade per scene: time-of-day storytelling (morning houma, noon glare, sunset button) with one grade change reserved for the emotional turn, as in scene I.

### 3.7 Action through dialogue
- Houma is character-in-scene acting/talking, not narrator-over-pictures. Transfer: the speaking character performs the action the line describes (or its comic opposite) while talking; listener reaction (expression change) lands on the punch phrase. `fala` (talking) face + gesture keys on phrase anchors; other character's `susto/duvida/esperto` reaction is the visual joke.
- Stagger crowd/background starts so movement continues until last word ends; nobody exits early leaving a dead frame (directing.md timing rule). Background neighbours keep living (tea pouring, sweeping, dominoes) at low amplitude.
- Overtake/reveal/impact completes ~10f before scene change so it reads before the wipe.

### 3.8 Final-seconds check
- Draft stage: contact-sheet scene changes **and last second of every scene** — stills miss drift: prop crossing face, crowd leaving before sentence ends, overtake landing late. This is the single most transferable QA habit.
- Final film: last scene button held long enough to read (scoreboard held ~1.5s after last word in model: captions end 1200 = film end; "zero." chunk 1150–1200). End on the joke object, not on movement. No dead tail, no cut-off word.

### 3.9 Occlusion
- Explicit occlusion audit per proof still + draft sheet: guns/poles/tables/other characters upstream; Houma: door frames, awning poles, café tables, hanging signs, foreground neighbours, laundry lines. Check face, sign, and joke object separately.
- Planned occlusion (wipe transitions, FG blur pass) is directing; unplanned occlusion is defect. The difference is whether it's in the shot plan table.

### 3.10 Horizontal / vertical
- Upstream is vertical-first (1080×1920 claimed; supplied file 720×1280). Houma GPI format decision is owner's; method transfers either way, geometry doesn't:
  - **Vertical:** caption band y≈1376/1920 (72% height); stack FG/MG/BG in depth, subjects centre-column, heads below top safe area, signs above captions. Camera moves favour push/rise/skim over lateral travel.
  - **Horizontal (16:9):** caption band bottom ~85% height; use lateral space for two-shot dialogue (speaker left, listener reaction right — reaction visible without cut), tracking shots read better, FG occluders at frame edges. Re-block, don't crop: a vertical composition centre-cropped loses FG/BG layering and sign placement.
  - Author shot plan with aspect as a column; proof stills rendered at delivery aspect + phone-size downscale check. If both aspects needed, shoot wider master (more set) and reframe per aspect with separate caption-safe checks — budget as two QA passes, not one.

## 4. Autonomous QA gates replacing human approvals

Upstream workflow stops for user approval 4× (script, shot plan, stills, draft). Owner gates for Houma are strategy/launch/spending/publishing + judging finished candidates; routine editorial is agent-made (PP). Replacement gates — each must produce evidence, fail = fix internally, never escalate routine failures:

| Gate | Replaces | Automated/agent checks | Evidence |
|---|---|---|---|
| G-Script | Stop 1 | Facts vs sources file; ≤ target words; spoken-form column complete; Darija corrections (DRJ) applied; no invented numbers | SOURCES.md + script diff |
| G-Plan | Stop 2 | Shot table complete: scene/frames/phrase/picture/joke+anchor frame; one idea/scene; angle differs from prev; FG/MG/BG named; wipe object named; occlusion risks listed | Plan table |
| G-Stills | Stop 3 | Proof frames at joke-landing anchors; 7-point checklist per still (independent QA agent, not builder); Arabic shaping; contact frames; caption-band clearance; phone-size downscale legibility | Contact sheet + checklist verdicts |
| G-Draft | Stop 4 | Every-3rd-frame draft sheet; scene-change frames; **last second of every scene**; crowd-still-present at last word; reveal completes ≥10f pre-cut; shake only at planned beats | Draft sheet + defect list |
| G-Final | §8 QA | Size/fps/length vs spec; black/frozen/flash frames; loudness (−16 LUFS house target from DOC-001 practice); caption timing vs measured phrase spans; credit line present (licence) | QA report stating checked / not checked |
| G-Owner | — | Finished candidate only: ahane's eye/ear. Scores are diagnostics, never approval. | Watchable compressed version + ZIP + one report |

Honesty rule carried over from SKILL.md §8: report what was **not** checked (e.g. not watched in motion at full res, music not judged by ear, Darija timing phrase-level not word-level).

## 5. Open GAPs for parent
1. Supplied Emu MP4 not located/watched; 720×1280/~48s (owner) vs 1080×1920 claim vs 40s/1200f model — three different artefacts. Shot grammar above is text-inferred.
2. Engine version fork: local skill = Python/Blender (`plano.py/cena2d.py`); upstream now C++. Which to adopt/adapt is undecided; directing method is unaffected, implementation cost is not.
3. Arabic/Darija lettering + RTL captions in engine: unproven.
4. Darija word alignment: phrase-level only until validated aligner exists; do not invent word times.
5. Credit obligation (github.com/paullabs) on any output using the engine/material; no selling the skill/engine as product/template.
