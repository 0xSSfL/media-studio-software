# Dependencies & licences — packages/houma

Own code is proprietary (repo `LICENSE`). Nothing below is vendored;
all are external system/pip dependencies or documented services.

## Runtime (measured on the production machine, 2026-12-24)

| Dependency | Version used | Licence | Used by |
|---|---|---|---|
| Python | 3.12.3 | PSF | all scripts |
| Pillow (with libraqm for RTL captions) | 10.2.0 | HPND | renderer, episode, assets, plates, branding, experiments |
| numpy | 1.26.4 | BSD-3-Clause | renderer, episode, audio_synth, assets, experiments |
| scipy | 1.11.4 | BSD-3-Clause | asset rebuild; runtime face/part cleanup, material and plate finishing; `ndimage` and `spatial` |
| ffmpeg / ffprobe | 9.1 (system) | LGPL/GPL by build | encode, loudness, stem duration/envelope |
| Noto Sans Arabic / Noto Kufi Arabic / Noto Naskh Arabic fonts | system | SIL OFL 1.1 | captions, branding, genuine-2.5D sign |
| DejaVu Sans Bold font | system | DejaVu licence (permissive) | guides, branding Latin |

Font paths are system paths (documented in each script);
`HOUMA_FONT` overrides the episode caption font. Fonts are never
committed. Font licence audit for commercial publishing remains a GAP
to close before launch (Noto OFL / DejaVu terms above are the upstream
licences; verify the exact distro packages before publishing).

`requirements.txt` pins the historical base-renderer pip set used; install into a venv, nothing
is installed automatically. Optional font cmap QA needs FontTools. SVG rasterization uses system librsvg-2/Cairo/GObject, Inkscape, or a restored PNG prop atlas. Native C rasterization needs a C compiler. Director R1c is an exact separate historical replay with its own newer runtime listed in its untouched README; do not treat these base pins as an R1c lock.

## Services (no credentials in repo)

- **ElevenLabs — selected voice provider** (owner decision 2026-12-24).
  No adapter code or keys here yet; integration contract is per-line
  stems `voice/<line>-<speaker>.mp3` replaced by filename.
- **Temporary built-in TTS** (`HOUMA_TTS_BIN`, default `/opt/hatch/bin/tts`)
  generated the current placeholder stems (voice labels in
  `production/lines.py`). Commercial rights NOT cleared — never publish
  these stems. Alternative TTS research (Audar/Habibi/NeuTTS/Tilas) is
  parked by owner decision.

## Explicitly excluded third-party work

- historias-em-codigo / paullabs 2.5D skill — custom no-sell licence;
  read-only analysis only (`experiments/upstream-audit.md`), no code
  copied or executed in this package.
- Sculta (GPL-3.0, subprocess reference only), Bob (MIT, external
  engine), Blender (GPL, external), Three.js (reference only) — none
  used by this package's code; see repo `THIRD_PARTY_NOTICES.md`.
- Reference videos/frames (Emu War, sieusns) — copyright-restricted,
  metadata only, never copied.
- Image-model generated artwork/plates (Director cast sheets,
  assets-v2 source-gen, environment raw plates) — own production
  assets preserved in D18, not git; disclosure (صور توضيحية) and
  provider-terms review required before publishing.

- Director intervention/The Leak examples: Pillow+RAQM, numpy, ffmpeg (libx264 or OpenH264), Blender only for plate regeneration, librsvg/cc only for p3 props raster paths.
