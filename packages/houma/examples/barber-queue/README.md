# Episode example — Houma «الطابور ديال الحلاق» (2026-12-25)

Episode production code, **not a generic engine**. 95 s, 23 shots
(`episode_board.json`), native 1920×1080 + 1080×1920, 24 fps, silent
stems (`publishable=false`; ElevenLabs voice replaces `stems/voice/*.wav`
by filename later — no paid call in this pipeline).

Method: Blender barbershop plates (`dot/barbershop_world.py`, 5 native
plates + anchors; media not in git) + registered 2D cast IK
(`dot/performance.py`) + grip-attached painted props
(`dot/grip_motion.py`, `dot/barber_props.py`; detached grip = 0 by
construction) + procedural ginger cat + RTL Darija captions.

```bash
export HOUMA_ASSETS=/path/to/cast-root        # houma-excellence/ or parent
export BARBERSHOP_PLATES=/path/to/plates      # barbershop_{wide,medium,close,portrait,portrait_close}.png
python3 render_episode.py stills OUTDIR       # contact sheets H+V
python3 render_episode.py render OUTDIR --workers 4
# OUTDIR: masters H/V (silent AAC slot), 540p light versions, shards/,
# shard-metrics.json, stems/ (silent, publishable=false), captions-darija.srt
```

Known limits: barber is arms/cape/scissors only (no barber cast member);
seated = squat + feet override, not true bench contact; camera moves are
crop-window moves over plates; mirror reflections are the plate's, cast
does not reflect; mouth flap is not lip-sync. Independent QA + owner
eye/ear required before any publishable claim.
