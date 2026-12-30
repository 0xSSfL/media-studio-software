# Episode example — Houma «الطابور ديال الحلاق» (2026-12-25)

Episode production code, **not a generic engine**. Commercial production
is separate from software/integration/generalization work: this folder
exists to finish a competitive video with existing capabilities,
reuse-first. 95 s, 23 shots (`episode_board.json`), native 1920×1080 +
1080×1920, 24 fps, silent stems (`publishable=false`; silent is not
finished — ElevenLabs voice replaces `stems/voice/*.wav` by filename
only under the existing owner voice/rights gate, no paid call here).

Method: Blender barbershop plates (`dot/barbershop_world.py`, 5 native
plates + anchors; media not in git) + registered 2D cast IK
(`dot/performance.py`) + grip-attached painted props
(`dot/grip_motion.py`, `dot/barber_props.py`; detached grip = 0 by
construction) + procedural ginger cat + RTL Darija captions with
speaker names (no burned stage directions).

## Production discipline (owner-approved 2026-12-25)

- **Pre-render artistic QA gate:** render stills + the hardest shot
  (S14 cat reveal, both formats) and get independent review BEFORE a
  full render. Never discover blocking defects after 46 shards.
- **Targeted repairs:** defect map shot → shard; re-render only the
  affected shards (`--shots S14,S16`), masters re-concat from shards.
  `metrics` re-measures reach/grip/frame-diff for existing shards
  without re-encoding.
- **Least-expensive settings at required quality** (Dot recipe, not
  rigid if a scene demonstrably needs more): plates ≤24 Cycles samples,
  no OIDN; shard/light encode CRF 21 `veryfast`. The 2026-12-25 repair
  masters were rendered CRF 16 `medium` before this lock and retained —
  not re-rendered for settings alone.
- **CPU discipline:** one heavy job at a time, `--workers 2` default
  (4 workers OOM-killed a shard encode under parallel-lane load).
- **Reuse-first sets:** existing plates/cast/props before any new build.

```bash
export HOUMA_ASSETS=/path/to/cast-root        # houma-excellence/ or parent
export BARBERSHOP_PLATES=/path/to/plates      # barbershop_{wide,medium,close,portrait,portrait_close}.png
python3 render_episode.py stills OUTDIR       # contact sheets H+V (QA gate)
python3 render_episode.py render OUTDIR --workers 2 [--shots S14,S16]
python3 render_episode.py metrics OUTDIR --workers 2   # re-measure shards
# OUTDIR: masters H/V (silent AAC slot), 540p light versions, shards/,
# shard-metrics.json, stems/ (silent, publishable=false), captions-darija.srt
```

Known limits: barber is short forearms/cape/scissors only (no barber
cast member); seated = squat on a drawn waiting chair, not true bench
physics; camera moves are crop-window moves over plates; S01/S21 mirror
reflections are composited, not plate reflections; mouth flap is not
lip-sync. Independent QA + owner eye/ear and final publication approval
required before any publishable claim.
