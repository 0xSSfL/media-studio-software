# Economics + repeatability — Houma EP3 «الدفتر ما كيكدبش» (2026-12-24)

Phase E question: can a **second distinct story** be produced from the EP2
system without redesign? Answer measured below. Cash **$0** (G0): built-in
TTS, local render, synth audio, pre-existing assets. Nothing published/sent.

## Output

67.5s vertical complete episode (target 45–75s), 24 beats, 2025 frames
@30fps. Master `out/ep3-1080x1920.mp4` (16.6 MB) + lightweight
`out/ep3-720x1280.mp4` (5.3 MB) + `out/ep3.srt` + thumbnail
«الدفتر ضاع!» (1080×1920 + mobile proof). Integrated loudness −16.6 LUFS
(measured on lightweight), true peak −1.26 dBTP.

## Reuse vs new (measured inventory)

| Layer | Reused unchanged | New for EP3 |
|---|---|---|
| Code | `renderer.py` 447 + `episode.py` 1000 + `audio_synth.py` 115 = **1562 lines**, zero production files modified | `ep3.py` **342 lines** (script, beats, 2 inserts, thumb, CLI) → ~82% of code by lines is reuse |
| Cast raster | All **4 leads** from assets-v2 (manifest: 215 character parts + 2 props; expressions, IK limbs, blink/listener life) | **0** new character/expression assets |
| Environments | **4 plates** (01 hanout, 02 café, 03 doorway, 04 bakery — morning variants) | **0** new plates |
| Raster props | bag + crate (assets-v2/props) | **0** |
| Drawn props | notebook, envelope, tea, chair, cat (5, from episode.py) | **2 inserts**: hanout scale + notebook-under-it; open ledger + pencil |
| Gestures / staging | 14 existing gestures, walk/push-in/café-chair systems, 8 existing shots | 0 new gestures/shots |
| Audio | 4 voice mappings, ambience + 6 synth SFX types, loudnorm chain | 22 new temporary stems (same voices, modular filenames) |
| Story | Bible + PREMISES P2 (recommended EP3) | New script: 22 Darija phrase lines, complete arc |

**Raster-asset reuse: 100%** (no image-model generation at all this episode).
The only new visual work is two code-drawn inserts in the existing style.

## Time (wall clock, this lane, measured)

| Step | Time |
|---|---|
| Explore bible/premises/production + write script/beats/inserts/thumb code | ~5 min agent |
| Voice stems, 22 lines, 4-parallel built-in TTS | **18.8 s** |
| Self-check stills + thumbnail + 2 framing fixes | ~1.5 min |
| Render 2025 frames, 3 foreground chunks (174.3 + 166.0 + 94.8 s) | **435.1 s (7.3 min)** ≈ 0.21 s/frame |
| Assemble master + lightweight + SRT (incl. loudnorm) | **73.4 s** |
| Verify (ffprobe, frame extraction, loudness) | ~2 min |
| **Total lane wall time** | **~13 min** (owner time 0) |

Compare EP2: 149.9s episode, 4497 frames, ~8 chunks. EP3 at 67.5s needed
no new assets and no renderer changes — the marginal recipe is now:
script/beats (~5 min agent) + voices (~20 s) + render (~0.21 s/frame) +
assemble (~1 min). ElevenLabs remains a separate owner-approved spend;
stems swap by filename without touching beats.

## Honest limits

- Temporary TTS Darija pronunciation not ear-verified; owner ear required.
- Self-check stills only — independent QA is a separate step; not a
  publishable claim. Final café frame is crowded (4 leads + chairs).
- Render is CPU PIL; ~0.21 s/frame is the repeatability bottleneck, not
  asset creation.
