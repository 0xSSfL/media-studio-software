---
name: video-analysis
description: Reverse-engineer reference videos and channels (Nouh, TOI, Last One Alive, Daily Clips Central, any competitor/format) from actual animated/audiovisual sequences — movement, performance, camera, editing, storytelling, sound, production method. Use before imitating a format, designing a new production approach, or judging why a video works. Never copy characters, story, assets or branding.
---

# Video Analysis & Reverse Engineering

## Activation
Owner drops a channel/video, asks "why does this work / do like them", a new
format is proposed, or a production approach needs a benchmark. Recover
existing research first (Obsidian Channel Dossiers, Drive analytics folders,
prior REPORT.md) — build on it, never repeat completed work.

## Canonical references
- Channel Dossiers folder `1z0RDrjXQWkI6oPSPkglitk_0o-WCYA2F`, index
  `1ZPzwoCCv3XfrjVzkIo_G4Wutbw2rW5JF`. Analytics/evidence folders live in
  Creative Studio Intelligence → Viral Clipping (Nouh `1v0QnLRBWWOH9xqs7zc0CbvUQBnJEGcTc`,
  Daily Clips Central `1w-tNiaO5z5smvZ60eD0k4LcH934IqcxJ`).
- Per-channel rule: every video's tags, comments (they show what people
  want), thumbnail, SRT/transcript, frames — individual files, own folder.
- Tools: yt-dlp, ffmpeg/ffprobe, `packages/media_intelligence`
  (forensics: cuts/silence/freeze/loudness; scene extraction; ASR).
  External video-analysis skills only after licence/security/benchmark check.

## Workflow — actual sequences, not screenshots
1. **Evidence pack**: metadata (views/age/duration/subs, median not mean),
   transcript/SRT, comments sample, tags, thumbnail at 160/120px, contact
   sheets. Label fact vs inference; never fabricate stats.
2. **Watch motion**: extract 3–6 representative sequences (opening, a walk/
   gesture beat, an interaction, climax, ending) as short clips + frame
   strips at 4–8fps. Analyse: walking cycles/translation, gesture arcs,
   body acting (anticipation/recoil/settle), facial reaction timing, pose
   transitions (held keys vs interpolation), character interaction staging,
   camera (locked/pan/zoom/scale changes wide→close→insert), environmental
   integration (grounding, shadows, parallax), edit rhythm (meaningful
   change every ~0.5–2s?), sound design (voice energy, Foley, music, silence).
3. **Production inference**: how is it actually made? Limited-animation
   direction system vs full frame-by-frame vs rigged 2D/3D vs AI video.
   Estimate complexity/cost per finished minute; name the reusable system,
   not the surface style.
4. **Why it entertains**: hook in first seconds, countable rule/stakes,
   escalation ladder, foil contrast, relational cost, payoff + ending
   question. Separate packaging (thumbnail/title) from retention (story/
   performance) from distribution (cadence/catalogue/anchor).
5. **Transfer, don't copy**: write the original adaptation for our channel —
   what we adopt, adapt, reject, and the smallest real benchmark that proves
   it (short original scene, independent QA, owner eye/ear, audience test).
6. **Archive**: REPORT.md + evidence as individual Drive files in the
   channel's analytics folder; index link in Obsidian; lessons into the
   relevant skill in the same change.

## Proven examples
- **Nouh @if.nouh1** (1 video, 157K views/14h): not full frame-by-frame —
  directed limited animation: strong key poses, fast face swaps, reaction/
  prop inserts, wide→close→insert scale changes, calm-hero vs panicked-foil
  contrast, one-word thumbnail «ارحمني!». Lesson = direction system +
  articulated rig, original characters only.
- **TOI / Last One Alive / chno_yetra**: countable rule → cold open → ladder
  دار→حومة→مدينة→المغرب → mom/derb → relational cost → climax choice →
  warm reset → ending question. Saturated premises listed in dossiers.
- **Daily Clips Central**: 1 long/day, anchor streamer, trend same-day,
  face-left thumbnail; wins on cadence/catalogue, no opening craft — our
  opening law stays the differentiator (see clipping skill §11).
- **Gemini film review (Sky)**: timestamped defect checklist method —
  hook/pacing/animation/props/voice/lip-sync per segment, prioritised fixes.

## Acceptance criteria
- Claims cite timestamps/frames/numbers from the actual video; assumptions
  labelled. Motion claims come from sequences, not single frames.
- Report ends with adopt/adapt/reject + benchmark plan + complexity estimate.
- No copied characters/story/assets; rights status stated.
- Independent reviewer can re-derive the conclusion from the evidence pack.

## Operational recipes (from independent-agent test, 2026-12-31)
- Scene cuts: `ffmpeg -i in.mp4 -vf "select='gt(scene,0.08)',showinfo" -f null -`
  — threshold 0.35 misses limited-animation scale jumps; start at 0.08.
- Freeze/holds: `ffmpeg -i in.mp4 -vf freezedetect=n=-60dB:d=0.5 -f null -`;
  report every hold >0.8s (non-gag) / >2s (any) with timestamps.
- Strips: `ffmpeg -ss T -t D -i in.mp4 -vf fps=6,scale=320:-1,tile=6xN strip.jpg`;
  contact sheet at 1–2fps for structure. Measure scale jumps by subject
  height ratio between adjacent strips; foot-slide = stride length vs
  ground translation per cycle.
- Audio: volumedetect + silencedetect (`noise=-40dB:d=0.5`), waveform/
  spectrogram images; if you cannot listen, label timbre/voice claims as
  inference from spectrum, never fact. ASR route per voice-darija-audio skill.
- Local-file branch: no views/comments/tags → mark N/A explicitly, state
  rights provenance source, analyse the file only.
- Complexity estimate basis: count poses/faces/characters/backgrounds/props
  and finished seconds; report relative build vs marginal cost — never
  invent hour/dollar figures without a measured reference.
- Benchmark rubric (pass/fail): hook ≤2s (short) or ≤20s (long), no freeze
  >0.8s non-gag, anticipation/recoil/settle on reactions, planted feet,
  audio present every beat, ending payoff/button. Severity: blocker =
  rights/copying/unreadable story; major = dead holds, continuity, sync;
  minor = polish. Evidence contradicting proven examples wins — update skill.
- Archive permission: read canonical IDs freely; uploading/moving Drive or
  Obsidian files only within the brief's stated scope.
