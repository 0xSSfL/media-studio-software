---
name: clipping
description: Produce authorized long-form streamer clips and Shorts (Tfue, VodkaFunky, Bougassaa, Ilyas IRL, viral IRL and paid campaigns) with owner-approved opening, full quality, truthful generated thumbnail, tags gate, Drive outputs and review gates. Use whenever detecting, selecting, transcribing, rendering, packaging, reviewing or publishing a clip.
---

# Clipping — Full Pipeline, Owner Rules (ACTIVE 2026-12-31)

Canonical owner instructions. Check Obsidian AI Workspace Viral Clipping notes
(Heists Daily system + Lessons OWNER RULES) before starting anything; latest
owner rule wins. Never forget these gates. Owner corrections are cumulative —
apply them without being re-taught.

## 0. Detector — never miss a stream (every 3 hours)
- Every 3 hours check Tfue (Twitch), VodkaFunky / Bougassaa / Ilyas (Kick)
  and viral IRL streamers: new live started, live ended with VOD ready,
  viral/insane moments breaking out, new paid campaigns.
- Compare with previous state/watermarks; never re-scan or re-report the
  same stream/VOD/campaign. Report only new live, ended VOD, viral breakout,
  new campaign, or blocker. Quiet if unchanged.
- When a VOD ends, queue the full scan below immediately and create clips —
  be first. Casino/slots segments are excluded from the queue always.

## 1. Understand the FULL stream first — transcription is mandatory
**No clip, opening, title or thumbnail before this step is done.** Guessing
the story from frames alone caused repeated owner corrections (wrong house,
wrong protagonist, silent zoom). The story context lives in what the
streamer SAYS.
- Scan the whole live/VOD: frames (contact sheets, ~30s), chat, and
  **transcribe the speech**. Owner rule (2026-12-31): Studio clipping
  normally transcribes the FULL live/VOD, not only candidate segments;
  segment-only ASR is the exception and must be labelled as such (state
  which ranges are missing). Translate where needed (Darija → meaning).
- Tools live in this repo: `tools/transcription/transcribe_vod.py` (full
  VOD, chunked/resumable, merged `[H:MM:SS]` transcript + JSON sidecar;
  README there for install/run) and `packages/media_intelligence/asr.py`
  (selective segment ASR). Never write one-off ASR scripts next to a VOD.
  The merged full transcript belongs in the Drive Studio clipping folder
  for that streamer/date (`Studio/01-Clipping/<Streamer>/...`) as an
  individual file — never ZIP-only, never only on a local PC.
- ASR order: TinyASR + fihrIA first for Darija, then fast-whisper verify;
  English routes to fast-whisper — state honestly which was used. ASR on
  overlapping shouting Darija is unreliable: never claim an exact spoken
  line, name, amount or intention that ASR + frames + audio did not verify;
  flag it for the owner's native ear instead.
- From transcript + frames, write down before cutting: what actually
  happened, in order; who acts vs who watches (never attribute a teammate's
  action to the named streamer); the stream context that makes it matter
  (e.g. server wipe → they just bought a new house/settlement → this is
  their first bank — that context IS the story, and packaging must match
  the real house/scene in the game, never an invented nicer one); where the
  plan/intention is spoken; where the funnier payoff moment is.
- **Prior-story context is mandatory, not optional (owner correction
  2026-12-31).** A clip is not understood from its own range alone. Before
  ranking/selecting, reconstruct the chain that gives the moment meaning:
  previous streams/clips and alliances/enemies, wipe/server changes, who
  helped or betrayed whom, what was promised/threatened earlier, and what
  changed today. Check the minutes BEFORE the candidate range and earlier
  in the same VOD (and prior VODs/owner context when the story continues
  across days). If you cannot state "before this, X; then Y changed; so
  this moment means Z" in one breath, you do not understand the clip yet —
  do not choose the clip, opening, title or thumbnail. Garbled ASR is a
  reason to verify with frames/chat/owner context, never a licence to
  package only what frames show.
  Worked example (Vodka, 2026-12-31 VOD): a Moroccan clan had HELPED Vodka
  fight EVIL on the old server; after the wipe both landed on the SAME new
  server and became enemies; they met (~03:24:22), talked about old-server
  behaviour, started talking shit, Vodka killed them fast — that short
  meet/kill is not itself a long clip, it is the fire-starting context for
  the later clan/base war. Packaging that war as generic "base raid /
  bodies loot" was wrong. Same VOD, bank story: wipe → new house → FIRST
  bank after the wipe; "bank heist" alone loses the story.
- Rank multiple story candidates from a big live — a big live yields more
  than one clip, never just one. Verify chronology of every segment.
  Rank by story meaning with context, not by loot/fight frames alone.

## 2. Selection: one full story, insane hook
- Long video, not fragments: ideally 15–25 min, one storyline beginning
  problem/poor state → middle money/fights/raids → payoff ending
  (Heists Daily model). Multiple insane scenes only if one story is weak.
- Insane/amazing moment required; the streamer himself acts — not merely
  laughing at others. If it does not make the owner want to watch, discard.
- Casino/slots are NOT part of the game — always excluded, never in clips,
  never presented as a discovery. (A teammate username containing "casino"
  is not casino content; verify context.)
- Rights NONE/HOLD unless owner explicitly accepts risk for a specific
  publish. Expectation a creator won't strike is not permission.
- Credit streamer username first in description, always.

## 3. Opening — ALWAYS, creative not template
The opening captures people; it is the most important part. Understand what
the streamer says before building it; be smart and creative inside this law,
never a fixed-length/fixed-face template.
- Structure: teaser spoken question highlighting the best/funnier moment
  (payoff withheld) → black beat → camera zoom-in on the streamer **only
  while he actually talks** (plan/intention line, stream-start explanation
  is good because he explains the story) → funnier payoff moment at the END
  of the opening, shown complete (die/FAIL complete, then his shocked
  reaction, e.g. hand on head) → clean switch/transition into the clip.
- **Opening source = the streamer's own explanation BEFORE the clip
  (owner correction 2026-12-31).** Always search the minutes before the
  candidate range (and the stream start) for where he says the plan in his
  own words — "we're going to raid this clan", "we're going to take the
  bank" — and build the teaser/talking-zoom from that explanation beat.
  That spoken intention carries the prior-story context (§1) into the
  first seconds; a viewer must feel the war/story immediately.
- **Never a looting/inventory teaser.** Opening on the streamer looting
  bodies, opening inventories or sorting loot is rejected even if it is
  the payoff — it reads as boring gameplay and hides the story (owner
  rejected exactly this on the Vodka clan-war clip, 2026-12-31). Loot is
  payoff inside the story, not the hook. Teaser = spoken question /
  confrontation / threat / plan, payoff withheld.
- Zoom with the game still showing is often better than full-screen face.
  Never a long fixed full-face hold. Opening length follows the content —
  never fixed at ~16s.
- Talking verified by audio/ASR/waveform/mouth. Never silent looking, never
  mouth/side-cut zoom, full head centered, forehead/chin not cut, no
  chat/casino bar, no stretch.
- Edit out boring standalone loading screens inside the opening.
- Zero added text. Remove only the IN THIS VIDEO card/countdown — never
  remove the opening.
- Reviewer frame-reviews every opening second with own eyes before it
  reaches the owner. No exceptions, no "done" without review. Reviewer
  also checks the context chain (§1) is stated in the clip report and
  that opening/title/thumbnail tell that same story — a technically clean
  opening that packages the wrong story FAILS review.

## 4. Edit quality gates
- FULL QUALITY ALWAYS: highest source resolution/bitrate master
  (Tfue/Vodka 1920×1080 60fps Full HD, not 720, no upscale).
  Owner rule (2026-12-31): default video quality is 720p or 1080p, never
  360p — review copies minimum 720p, masters 1080p where source allows.
  A 360p file is internal analysis only, never the owner review copy. Check
  renditions first. No compressed upload file as public master; full
  masters go to Drive and upload via a route that accepts them.
- Approved edit must not change in a quality rebuild: every segment
  frame+audio verified against the approved version (HLS offsets caused
  the v5 failure). Clean attempt folders after final; keep one FINAL.
- Chronology verified; ending is the story's own ending, nothing unrelated
  appended (no random raid at the end).
- Sync QA at beginning/middle/end and joins, reported in ms.
- Understand speech before cutting joins — do not cut a line mid-meaning.

## 5. Thumbnail — generated, attractive, truthful, describes the clip
- Generated only, never coded/composited. Attractiveness is the importance.
- Take the clip idea and describe the actual clip: same real streamer face
  (verify identity vs a clear facecam frame — Vodka: beard + rimless
  glasses) and real game elements as-is. One clean scene, simple, not
  overdone: face 35–40%, giant amount/text, real loot/scene, red arrow.
- NO invented objects/places not in the clip: no pool/piscine, no luxury
  mansion, no suburban house when the real base is a desert trailer/
  settlement. Verify scene truth against source frames before sending —
  never send a thumbnail attachment without viewing it.
- Text once, no duplicated words, readable at 160px, correct language
  (Darija for Moroccan audience). Thumbnail + title must tell the same
  true story the transcript established (wipe / new house / first bank),
  not a generic rich-vault image.

## 6. Title, description, tags — publish gate
- Title must make people curious enough to click (aim 10/10): a truthful
  question/constraint, not a flat description of the outcome.
  Moroccan titles in natural Darija; English titles for Tfue/global.
- Description: credit first, correct natural Darija (never fusha, never
  wrong verb forms) — show the exact title/description text to the owner
  for correction when Darija packaging is uncertain. Chapters from
  verified timestamps.
- **Tags/hashtags are a publish gate — never forget them.** No publish
  without clean story-specific hidden tags (~8–11, Heists Daily model:
  game + streamer + streamer+game always, then story tags; never
  tag-stuffing) + hashtags at description end. Check what competitor clip
  channels use before packaging; check every published video has them.

## 7. Shorts funnel
- Cut Shorts from the long clips: funnier moments only — a Short that is
  not actually funny fails the gate (a painter drawing is not a funny
  moment). Vertical, hook in first seconds, payoff complete.
- Description: credit first + "watch the full video" link to the long
  video + hashtags/tags. Shorts exist to bring discovery to the long
  video and channel.

## 8. Analytics loop (CTR / AVD / AVP)
- Periodically pull YouTube Studio analytics (Ask Studio / Advanced mode)
  per channel: views, impressions, CTR, AVD, AVP, traffic sources.
- Read honestly: tiny samples swing wildly; Shorts loops inflate overall
  AVD/AVP — judge long-form by long-form numbers. 0% CTR on single-digit
  impressions = no discovery yet, not proven bad packaging.
- Act on it: discovery bottleneck → Shorts funnel + publish good clips
  (people don't know the channels yet); early drop-off → stronger
  thumbnail/title and opening first 30 seconds; then re-measure.

## 9. Paid campaigns (Content Rewards etc.)
- Detector checks new campaigns every run; join early only if geo/audience
  rules fit our accounts (verify brief: geo %, payout, budget left, format,
  disclosure). Most campaigns pay US/CA/UK/AU views only — measure viewer
  countries in platform analytics before heavy production; Moroccan
  audience on a geo-locked campaign can mean $0. Keep the Moroccan lane
  (L9TA, Darija) separate from paid English accounts forever.
- Clips only from official campaign footage, follow the brief exactly:
  hook text + logo throughout where required, #Ad disclosure, required
  caption/tags, submit within the campaign window (e.g. 30 min).
  Verify reference footage matches the brief before publishing.
- Publish/submit fast on the connected paid accounts when geo fits and the
  brief is verified; otherwise prepare the clip and report the exact
  blocker. Never fake UGC, botted views or engagement. Revenue is only
  real approved/paid amounts ($0 until then; first revenue = net ≥ $10).
- Stop on 429/rate-limit/provider block; report it, do not retry around it.
- Volume system: campaign sweep → batch produce → post at US hours →
  submit ≤30 min → tracker kill/scale. Every clip needs a tracker row
  (views/geo/approval/revenue) or it is not done.

## 10. Drive outputs, roles, publish gate
- Shared Drive N Income `Studio/01-Clipping/<Streamer>/Ready/<date>/<clip>/`:
  review copy + HD master + thumbnail + thumbnail-160 + title +
  description + report + source + contact. MD5 verify Drive = local.
  Owner prefers the clip in Drive to watch/check himself first.
- Never upload full VODs or full local project trees; outputs only.
  Research/transcripts as individual files, not ZIP-only.
- Main is manager/reviewer: specialists/clipper render, Main reviews the
  actual video/thumbnail/source frames, defects go back, only qualified
  results or real decisions reach the owner. Monitor the clipper time to
  time — exact progress/blocker/artifact/next, no idle, no vague "noted";
  if a specialist stalls with no verified artifact, Main takes the work
  over. Independent QA before the owner.
- Show the owner before publish unless he explicitly authorizes publish
  for that exact clip (paid-campaign clips are the fast-publish exception
  above). Private draft first when he says so. Remove duplicate uploads.
- Report exact state in full plain paragraphs: what happened, what it
  means, what next, what we wait for — links included, never cryptic
  fragments. No fake activity, ever.

## 11. Daily cadence system (Daily Clips Central benchmark, owner 2026-12-31)
Benchmark: @DailyClipsCentral, 3,178 longs, ~1 long/day, recent-30 median
52.5K views at 13.5 min. They win on cadence + anchor streamer +
trend-jacking + packaging, with NO teaser opening (raw VOD start) — our
opening law stays, it is our differentiator without their installed base.
- Cadence: target 1 long clip/day per active lane when source exists
  (Tfue = Loot Raid anchor, Vodka = L9TA anchor). A breaking trend (new
  game/mode/map/weapon, streamer return/comeback) never waits >24h.
- Mix: anchor streamer carries the lane; max 1 rotating viral
  guest/emotional-wholesome story per week, only if insane (their best
  recent video was emotional, not gameplay).
- Selection score: breaking trend + anchor + superlative stake
  (biggest/first/entire server/return) beats generic good gameplay.
- Title formula: Name + extreme stake + game/trend + open loop (.../!),
  ~60–70 chars, payoff withheld; Darija version for L9TA.
- Thumbnail confirmed: face-left 35–40%, real scene right, 0–4 word text
  only for a number/question, one clean scene.
- Packaging templates: prebuilt streamer+game tag blocks (clean count,
  no stuffing), description = credit first + CTA + 3 hashtags, every time.
- Daily-lane duration 12–20 min story-complete; 15–25 when story earns it.
- Shorts are discovery support, not the engine; daily long + suggested
  traffic is. Never copy competitor assets/titles/thumbnails verbatim.
