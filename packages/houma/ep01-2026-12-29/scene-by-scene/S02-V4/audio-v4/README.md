# Houma S02 V3 — Taher dialogue-only level correction
Owner requested a small Taher volume increase. No new voice generation; six exact cue slots only.

Inputs, unchanged, required to reproduce:
- Current V3 exact original movie: Drive file 13QnlEvGvZ3eLqN3uGsXRAhvgvH1Zq1nb, restore as /tmp/houma-restore/v3.mp4.
- Original day2 editable archive (SHA in receipt), restore as /tmp/houma-restore/day2.zip. Contains output/S02-dry.wav.
- Previous Audio-Balance archive 11JhQ2ynTqJnbtq8iHCZfokSm6pNxMAtU, restore as /tmp/s02audioarchive.zip.
- S02 V3 source archive 1RMBPJn3AFYn09kiy1xX6ZHGw9-AXGdgs, restore as /tmp/s02source.zip; contains corrected D031 dry.
- S02-prior-gain-config.json mirrors original manifest's S02 entry for audit.

Run: python raise_taher.py (Python, numpy/scipy, ffmpeg). Outputs exactly 4,196,000 48k stereo samples, 87.416667s. Audio WAV and AAC generated separately, not included in the code-only ZIP. Receipt records source SHA, actual correction, unchanged decoded non-target samples, D031 preservation and output SHA. Native pronunciation/listening certification unavailable.
