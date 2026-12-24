# Houma Phase E — repeatability (EP3)

Second distinct story produced with the EP2 system to measure reuse:
**EP3 «الدفتر ما كيكدبش»** (PREMISES P2, recommended EP3), 67.5s vertical.

## Reproduce

```bash
cd repeatability
python3 ep3.py voices                       # 22 temporary stems -> voice/ (skips existing)
python3 ep3.py timing                       # 67.5s, 24 beats, 2025 frames
python3 ep3.py chunk 0 675 out/seg-ep3/c0.mp4
python3 ep3.py chunk 675 1350 out/seg-ep3/c1.mp4
python3 ep3.py chunk 1350 2025 out/seg-ep3/c2.mp4
python3 ep3.py assemble out/seg-ep3/c0.mp4 out/seg-ep3/c1.mp4 out/seg-ep3/c2.mp4
python3 ep3.py thumb                        # thumbnail + mobile proof
python3 ep3.py stills 1 6 15 28 40 52 59.5  # self-check frames
```

`ep3.py` imports `../production/episode.py` + `renderer.py` unchanged and
monkey-patches only the line table, voice-stem path and output dir.
No production files were modified; no cast/plate redesign (G0, $0 cash).

## Outputs (`out/`)

- `ep3-1080x1920.mp4` master (30fps) + `ep3-720x1280.mp4` lightweight + `ep3.srt`
- `thumbnail-ep3-1080x1920.jpg` «الدفتر ضاع!» + `thumbnail-ep3-mobile.jpg`
- `../repeatability/SCRIPT-EP3.md` script · `ECONOMICS.md` reuse/time/cost
- `stills/` self-check frames + contact sheets; `voice/` modular stems

Independent QA is a separate later step; owner eye/ear before any publish.
