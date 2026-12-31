---
name: voice-darija-audio
description: Voice casting/TTS, Darija dialogue production, audio mix and lip-sync timing. Use for Fish/ElevenLabs/VoxCPM2 work, cue ledgers, Darija corrections and sync QA. Full AI voice only; owner never records.
---

# Voice, Darija & Audio Production

## Rules
- Approved voices: Fish + ElevenLabs (consistency required); free-only unless
  cost/licence approved. Community voices with `licensed:false` = commercial
  HOLD. Rights/release gates stay until owner approval.
- A production plan requires a selected or locked voice and verified commercial rights for commercial use; candidate voices do not become approved by a cache hit. Non-finite spend limits fail validation. Archive verified audio, stems, cue clocks and hashes in authorized Drive before the worker ends.
- Darija: natural spoken Moroccan, conceived in Darija. Corrections go to
  the AI Workspace Darija bank (never Live_Style). Owner-approved corrections
  are cumulative — never blindly apply external suggestions that reverse
  them (Gemini D021/D071 lesson); native owner ear is final gate.
- ASR order for transcription: TinyASR + fihrIA first, fast-whisper verify;
  state honestly which ran; never claim exact lines ASR didn't verify.

## Workflow
1. Cue ledger: every cue ID, character, exact text as sent, acting tags,
   start/end on the master clock, retakes superseding grouped parts
   (Sky: 91 cues, G01–G39 + R017/R019, 685.000s clock).
2. One fixed reference/identity per character; check timbre separation
   (similar voices blur in crowd scenes), panic/urgency energy vs stakes —
   flat conversational panic is a defect.
3. Mix: dialogue intelligibility first, Foley/music under, loudness/true-peak
   QA, no clipping across cuts, laughs timed to animation beats.
4. Lip-sync: mouth authored to the actual final audio timeline. If dialogue
   timing changed, re-time — never mux new audio onto old lip animation.
   Verify cue offsets (ms) + correlation at beginning/middle/end/joins;
   aperture timing ≠ certified phoneme closures, say so honestly.

## Acceptance criteria
Ledger complete and archived; identities consistent; Darija native-ear pass;
sync QA numbers reported; licence status per voice stated.

For measured mouth-aperture timing, use `packages/voice/cue_clock.py` with hash-verified actual processed stems and the declared envelope clock; reject forecast rows. Optional local VoxCPM2 audition is documented separately, not an automatic replacement for the incumbent; no runtime/weights or private takes in Git.
