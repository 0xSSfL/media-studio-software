# Third-party notices

Our code is proprietary (see LICENSE). The following third-party work is
adapted, referenced or required as an external dependency. Nothing below
is vendored into this repository unless explicitly stated.

## Adapted concepts (clean-room reimplementation)

- **Clipmint** (MIT) — moment-selection/QA concepts in
  `packages/clipping/` were reimplemented clean-room from studying the
  upstream design (commit `84dc0c0`); no upstream source code is included.
  Upstream: github.com/bennettc1213/clipmint-app. Licence text verified
  verbatim against the upstream `LICENSE` file at that commit
  (2026-12-24); reproduced in full below so the notice travels with any
  copy or substantial portion, as the licence requires:

  > MIT License
  >
  > Copyright (c) 2026 Bennett Church (BencStudio)
  >
  > Permission is hereby granted, free of charge, to any person obtaining a copy
  > of this software and associated documentation files (the "Software"), to deal
  > in the Software without restriction, including without limitation the rights
  > to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
  > copies of the Software, and to permit persons to whom the Software is
  > furnished to do so, subject to the following conditions:
  >
  > The above copyright notice and this permission notice shall be included in all
  > copies or substantial portions of the Software.
  >
  > THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
  > IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
  > FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
  > AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
  > LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
  > OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
  > SOFTWARE.

## External tools (documented pinned dependencies, not vendored)

- **yt-dlp** (Unlicense / public domain dedication) — media/metadata
  retrieval. Pinned version and download recorded in
  `packages/media_intelligence/README.md`; binary never committed.
- **ffmpeg / ffprobe** (LGPL/GPL depending on build) — media forensics,
  rendering, loudness. System dependency.
- **faster-whisper** (MIT), **ctranslate2** (MIT), **onnxruntime** (MIT),
  **PyAV** (BSD), **numpy** (BSD), **opencv-python-headless** (Apache-2.0)
  — optional ASR/vision dependencies, pinned in package
  `requirements.lock.txt` files. Model weights are never committed.
- **fihrIA-ASR 0.6B** (Apache-2.0, fihriaLab; finetune of
  Qwen/Qwen3-ASR-0.6B, Apache-2.0) — provisional Darija ASR engine
  referenced by pinned identity only in
  `packages/media_intelligence/language_bridge.py` (`ENGINE_PINS`) and
  `config.example.json`: GGUF repo rev
  `9214202587e33a5d26772567df96ab529b5e5343`, Q4_K_M + BF16 mmproj
  SHA-256 pinned. Weights never committed; retain licence/attribution
  with any copy. Training-data provenance needs a rights opinion before
  commercial dependence on the model itself.
- **Silero VAD** (MIT, snakers4) — v6.2.3 ONNX referenced by pinned
  identity/hash only; **llama.cpp** (MIT, ggml-org) — runtime ≥ build
  9199, localhost-only. Neither is vendored.
- **Pillow** (HPND) with libraqm — caption/graphics rendering;
  **numpy** (BSD-3-Clause) and **scipy** (BSD-3-Clause, assets rebuild
  only) — Houma renderer/production (`packages/houma/DEPENDENCIES.md`).
  Noto Arabic fonts (SIL OFL 1.1) and DejaVu Sans (permissive) are system
  fonts, never committed; licence audit before publishing is a recorded GAP.
- **historias-em-codigo / paullabs 2.5D skill** (custom licence: monetized/
  client use + credit github.com/paullabs, selling whole/part forbidden) —
  analysis only in `packages/houma/experiments/`; no code copied, vendored
  or executed. **ElevenLabs** is the selected Houma voice provider (service,
  no keys/code in repo); temporary built-in-TTS stems are placeholders with
  rights not cleared, preserved privately in D18 only.
- **Blender** (GPL) and **Bob** (MIT) — external production engines,
  referenced by the creative-studio registries only.

- **ricksclips style kit** (MIT) — origin of the Yusuf cast rig concepts;
  only our `cast.js` configuration ships, no upstream rig code. The notice
  must travel if rig code is ever extracted. Build-Up / Viral Shorts kits
  are referenced in the production-template README only, not vendored.

## Explicitly excluded

AutoClip (MIT, pinned upstream reference only), Sculta (GPL-3.0, subprocess
reference only), GSAP (proprietary), third-party media, fonts without a
verified licence, and all model weights.
