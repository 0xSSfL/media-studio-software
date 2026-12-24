# Third-party notices

Our code is proprietary (see LICENSE). The following third-party work is
adapted, referenced or required as an external dependency. Nothing below
is vendored into this repository unless explicitly stated.

## Adapted concepts (clean-room reimplementation)

- **Clipmint** (MIT, © Bennett Church) — moment-selection/QA concepts in
  `packages/clipping/` were reimplemented clean-room from studying the
  upstream design; no upstream source code is included. Upstream:
  github.com/bennettc1213/clipmint-app.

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
- **Pillow** (HPND) with libraqm — optional caption/graphics rendering.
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
