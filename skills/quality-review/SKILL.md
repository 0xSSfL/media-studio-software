---
name: quality-review
description: Independent QA of any Studio deliverable before it reaches the owner or publishes. Use for every video, thumbnail, note, build and report. Builder self-scores never count as approval.
---

# Independent Quality Review

## Chain
Specialist → Main/independent reviewer inspects the ACTUAL artifact (video,
thumbnail, source, build) → defects back for rework → full re-review → only
then owner. No premature/incremental output; report qualified result or a
necessary decision, in full plain paragraphs with links.

## Checklist (adapt per artifact, timestamp defects)
- Story understood from transcript/screenplay before judging packaging.
- Hook first 20s; pacing drags/rushes; static holds; ending button.
- Animation: body acting, planted feet, warping, frozen poses, continuity
  (costume/props), floating/compositing glitches, card/UI visibility.
- Voice: energy vs stakes, identity separation, Darija naturalness;
  lip-sync offsets in ms against final audio.
- Packaging: thumbnail truth/identity/160px, title curiosity, tags gate.
- Technical: ffprobe specs, MD5 Drive=local, sync QA, rights/licence status,
  no secrets/PII, real end-to-end test in actual runtime/host conditions
  (unit/CI/mock/preview alone insufficient; label unproven honestly).
- Validate declared durations, dimensions, loudness limits and timeouts as finite values; never allow invalid intent to bypass the media gate. Regional metrics are candidate evidence, not native listening or artistic clearance.
- Knowledge-first receipt present; incumbent comparison if replacing a
  solution; CSI-D21 baseline preserved, revision compared side by side.

## Acceptance criteria / verdicts
PASS / FAIL with evidence, valid vs subjective vs must-fix separated.
Never claim success without evidence; exact blocker + completed part + best
legitimate next step. Scores are diagnostics, owner eye/ear decides.
