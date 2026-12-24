# Economics log — Houma Phase C + EP2 (2026-12-24)

| Item | Cash | Agent/compute time | Notes |
|---|---|---|---|
| Voice stems (47 lines) | $0 | ~35s wall (4 parallel) | Existing built-in TTS, temporary/modular |
| Renderer v2 + episode builder | $0 | one agent session | PIL/numpy/ffmpeg, local |
| EP2 render 4497 frames 1080×1920 | $0 | ~8 chunks × ~60–95s foreground | ~0.10–0.15s/frame after shadow/bg caching |
| Phase C render 1241 frames | $0 | 2 chunks | Reuses EP2 beats/stems |
| Extras (thumbs/comparison) | $0 | ~80s | Baseline frames + v2 renders |
| Ambience/SFX/music | $0 | synth in code | Own generation only, no samples/library |
| Assets/plates | $0 marginal | pre-existing | assets-v2 + environments from earlier lanes |

- Owner time: 0 (eye/ear judgement still required before any publish).
- Marginal cost per future episode at this recipe: $0 cash + ~15–25 min
  compute (render) + voice generation; ElevenLabs later is a separate
  owner-approved spend decision, stems swap by filename.
- Failed render attempts (background workers killed/OOM) cost compute only;
  foreground chunk rendering is the documented reproducible route.
