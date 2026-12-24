<!-- Provenance: copied 2026-12-24 from viral-clipping
execution/real-clipping/editing-research/EDITING-PLAYBOOK.md
(2026-12-23, PROPOSED for production use; governed real-source clipping
samples). Sections 1-9 (operational selection/editing/QA rules) verbatim;
section 10 evidence table and Obsidian summary omitted as research record.
See ../PROVENANCE.md. -->

# EDITING PLAYBOOK — Real Intelligent Clipping
Date: 2026-12-23 · Status: PROPOSED for production use · Owner correction context: Gate 3A synthetic samples NOT accepted; this playbook governs next real-source samples.
Rule zero: **the moment is the product, editing is subtraction + emphasis.** Preserve original speakers/voices/reactions/context. No generated dialogue, no TTS replacement, no stock replacing scene, no pre-written scripts, no manual timestamps disguised as autonomous.

## 1. What makes a moment clippable (selection, before any edit)
A clip must pass all four, in order:
1. **Standalone:** a stranger who never saw the source understands who/what/why within 5s. Kill any moment needing "as I said earlier", unnamed "him/her/it", or prior-episode knowledge — or add ≤3s context (question card / preceding line), never a paragraph.
2. **One idea / one emotion:** question→answer, claim→proof, story→turn, setup→punchline, event→reaction. Two ideas = two clips or reject.
3. **Tension delta:** something changes — opinion vs consensus, number vs expectation, calm→shock/laughter/anger, failure→clutch. Flat agreement and general advice don't travel.
4. **Quotable line:** one sentence that works as on-screen text alone. If no line can be the hook text, it's not a clip yet.

Moment types ranked by reliability (podcast/interview): specific number/fact > strong disagreeable opinion > story with turn > tactical how-to > emotional peak (laughter/tears/pause) > debate/disagreement. Streamer/gaming: visible reaction to visible cause > fail/clutch > chat-triggered chaos > quotable rage/joy line. Reaction: source beat + reactor beat must both read in frame; if you must explain the source, reject.

Selection signals by content type (hybrid, transcription NOT mandatory):
- Podcast/interview: semantic first (transcript scan for ?, numbers, never/always/mistake, story markers) + laughter/pause audio peaks as confirmation.
- Gaming/streamer: audio energy/laughter/shout peaks + visual events (kill/fail/facecam motion) + chat velocity if legitimately available; transcribe only selected windows for captions.
- Moroccan livestream/Just Chatting: reaction peaks, direct-address lines, chat velocity, guest entrance/conflict turn; Darija ASR is weak — select on audio/visual signals, caption with human-corrected Darija.
- Reaction: sync point where source payoff and reactor payoff land ≤1s apart.

## 2. Universal structure (all formats)
Anatomy that recurs in winners: **0–1s hook → 1–5s context → build → payoff → stop/loop.**
- **First frame is already the moment.** Speaker mid-line / reaction mid-face / action mid-event. No logos, no "watch this", no host intro, no fade-in. First spoken words = strongest line, or cold-open the payoff line then cut back to setup only if meaning stays true and unmisleading.
- **Hook text on screen ≤8 words**, top safe zone, first 2–3s (podcast/business) or persistent small (streamer). It promises what the clip delivers; clickbait the clip doesn't pay = reject in QA.
- **Length = the thought, no longer.** Podcast/interview 20–60s typical (12–35s for cold-audience discovery; Diary-of-a-CEO-style trailer cuts run 90–120s only with escalating reveals every ~15s). Streamer/gaming 15–40s. Reaction 15–45s. End ≤0.5s after payoff lands; never trail into next topic, never end mid-sentence.
- **Loop option:** if final line naturally re-hooks the first, end on it without outro; do not force loops with repeated frames.
- **Context preservation:** keep the question if the answer needs it (trimmed), keep reaction shots that prove emotion, keep names/numbers exact. Reordering allowed only cold-open style with truth intact; never splice words into statements not made.

## 3. Pacing & cuts (quantified)
- Remove pauses >0.5s (streamer) / trim inter-sentence pauses to 0.2–0.3s (podcast). Keep emotional pauses (before punchline/reveal) — they are content.
- Cut filler/false starts/repeats; keep sentences whole. Jump cuts land on sentence boundaries (podcast) or emphasis words (streamer/business).
- Visual change cadence: podcast conversation = speaker change or every 3–6s, whichever first; business/Hormozi-style = jump cut/punch-in every 1–3s, 14–46 visual changes/min in edited shorts, median shot 1–4s; streamer build-up = cut/punch every 1–2s, payoff held longer (reaction needs air: hold 1–2s after peak).
- Raw single-take exception: if line + face carry it, zero cuts beats fake energy. Cadence serves tension, not a quota.

## 4. Reframing & speaker switching
- 1080×1920. Faces/action in top two-thirds; bottom ~25% and right edge are platform UI — nothing essential there.
- One speaker: crop-to-fill, face upper third, look-room toward gaze direction. Never tiny wide shot floating in blur.
- Two speakers, multicam: cut to active speaker each turn (crop per person). Two speakers, one wide: either speaker-swap crops, or stacked split (top/bottom) ONLY when exchange/reaction simultaneity is the point. Split-screen with both faces small + dead middle = anti-pattern.
- Gaming: facecam top (~640px) + gameplay centre-crop below (~1280px); crop gameplay to action centre, sacrifice minimap/HUD edges, keep killfeed/score only if it's the story. Just Chatting/IRL: full-bleed tight crop, no stack.
- Reaction: source and reactor both legible; reactor larger when reaction is payoff, source larger when event is payoff; switch emphasis with punch-in, not layout rebuild mid-clip.
- Face tracking: smooth, dead-zone, no jitter/overshoot; reframe on speaker change, not continuous pan. If tracking confidence low, locked crop on active speaker beats wandering crop.
- Blur fill: last resort only (no-cam gameplay, uncroppable wide), blurred+zoomed same frame, ≤15% of frame height total. Excessive blurred background = QA fail.

## 5. Captions (quantified)
- Burned in, every spoken word, sound-off readable. 1–3 words/screen streamer/gaming, 2–4 podcast/business, change every 0.5–1s, no gaps between caption chunks during speech.
- Position: middle / 55–60% down (chest height), clear of bottom UI and right rail; never over mouth/eyes.
- Style: heavy sans, white + thick black outline (or black-on-yellow box business style), ONE accent colour per clip; highlight active word or single key word per phrase (yellow=point, green=good/money, red=never/bad). If everything highlighted, nothing is. Slight scale-pop on keyword only.
- Accuracy is editorial: proofread names/numbers/brands/slang; ASR errors in captions = QA fail. Darija: Arabic script RTL correct shaping/joining, no uppercase/letter-spacing tricks (break joining), human correction priced in; 3arbizi only if channel identity demands it, consistently.
- Captions carry speech, hook text carries promise — don't duplicate both verbatim large at once.
- Kirinuki/localization lesson: translated subtitles + headline + source credit is a complete professional format; accuracy + context notes beat effects.

## 6. Zooms, overlays, sound
- Punch-in 10–20% (1.0×→1.25×→1.5× steps) on emphasis/punchline/reaction; tightest frame on payoff line. Alternate wide/tight every 1–3s only in high-energy formats. Zoom must crop, not upscale-soften: need source resolution headroom; soft zoom = fail.
- Reaction emphasis: punch-in + hold, optional replay (live once, then slowed/zoomed once) for biggest moment only; freeze/slow-mo on exact fail/clutch frame ≤1s.
- Overlays that earn place: hook text, name/lower-third first appearance, number/proof graphic when speaker cites it, literal noun pop-in ≤1 per 5s business style, chat message screenshot when chat caused the moment. Everything else decorative = cut.
- B/W flash, shake, meme inserts: streamer/comedy only, on punchline, ≤2 per clip; never podcast/business/serious interview.
- Audio: original voice loudest, loudnorm ≈−16 LUFS, music bed 19–35dB under voice or none; SFX (whoosh/boom/scratch) on selected cuts/zooms only, not every cut; sudden silence before punchline is a tool. Never replace/mask original reaction audio.

## 7. Per-format recipes
### A. FR/EN business podcast
Select: number/opinion/tactical line. Hook text ≤8 words FR/EN native phrasing. Speaker-swap crops, captions 2–4 words, punch-in on payoff sentence, proof number overlay when cited. 25–50s. No meme SFX, no blur card, no waveform. Legend/Finary lesson: capsules work because guest + claim are instantly legible; daily cadence + consistent identity, not effects.
### B. Interview (multi-speaker)
Keep question compressed (≤5s) or as text card; answer is clip. Reaction cutaway of host at emotional beat (1–2s) proves stakes. Stack only for disagreement/crosstalk. Diary CEO lesson: trailer structure for longer cuts — reveal withheld to end, title in caps promises it; short cuts = single revelation.
### C. Streamer / gaming
Open on loudest frame/reaction, cut back ≤3s context if needed. Facecam+gameplay stack, captions 1–3 words middle, punch-in every reaction, replay biggest moment once, end on reaction hold. Chat overlay only if chat is cause. Speed same-night beats polish next-day.
### D. Moroccan Darija livestream / conversation
Current local bar is low (split-screen screen-record, chat/UI visible, B/W flash, minimal captions — see evidence). Professional differentiator: clean face-tracked crop (no UI/chat unless story), hook text in Darija, accurate RTL captions human-corrected, reaction hold, no feud/defamation amplification. Preserve dialect words exactly; don't MSA-ify captions.
### E. Reaction
Both beats legible, sync ≤1s, reactor punch-in at payoff, source audio ducked under reactor line but audible at source payoff. Reject if source needs explanation.
### F. Arabic podcast (Gulf/Egyptian/Levantine)
Thmanyah/Finjan lesson: quote-led hook text (the aphorism on screen), calm pacing, guest close-up, sponsor/brand restraint, end card only after payoff. Story clips: keep listener laughter/reaction in frame. RTL captions phrase-level (2–5 words) readable, not word-strobe if it breaks reading.

## 8. Anti-patterns (QA auto-fail)
Excessive blurred backgrounds · generic marketing cards/waveforms as main visual · identical template across unrelated content · stock/TTS/fictional substitution · captions covering face or in UI zone · caption ASR errors (names/numbers) · zoom every second with no emphasis logic · SFX on every cut · hook text the clip doesn't deliver · ending after payoff / mid-sentence · tiny faces in wide shot · chat/UI screen-record as "edit" · misleading reordering/splicing · decorative overlays with no information.

## 9. Production checklist per clip (evidence for QA)
Source + rights status · source duration + selected timestamps · selection signal(s) used (semantic/audio/visual/engagement) + why this moment · autonomous vs manual decisions listed · hook line + hook text · cut count + caption words/screen · reframe mode · processing time/resources/cost · human intervention minutes · QA: relevance / context integrity / editing / caption accuracy / audio preservation / commercial readiness, each PASS/FAIL with frame evidence. No virality claims.
