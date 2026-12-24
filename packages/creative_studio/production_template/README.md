# Production template — structured scenes (Agent 06)

Reusable renderer for Moroccan curiosity/documentary episodes. Honest style
label: **animated documentary graphics** (diagrams, schematic maps, charts,
document/number cards, captions, fog/parallax atmosphere). Not character
animation, no 3D humans, no manual external generation queues, no paid
services.

Dependencies: `--validate-only` is stdlib-only. Rendering needs Pillow
(with libraqm for Arabic shaping/RTL; see ../requirements.txt) and
ffmpeg on PATH; missing either is a clear error, not a traceback.
`qa.py` needs ffmpeg/ffprobe; Pillow only for its contact sheet.

## Quick start

```bash
cd production_template   # inside packages/creative_studio
python3 render.py examples/demo-all-types.scene.json --validate-only   # stdlib only
python3 render.py my-episode.scene.json out/episode.mp4            # 720x1280@30 default from scene
python3 render.py my-episode.scene.json out/episode.mp4 --width 1080 --height 1920
python3 qa.py out/episode.mp4 my-episode.scene.json                # probe/loudness/black/captions/frames
```

Outputs land next to the MP4 (never in the source folder): `captions.srt`,
`narration.txt`, `render-report.json` (wall time, frames, sha256, warnings,
voice status, cost). The MP4 is written as `*.part.mp4` and atomically
renamed — a killed render never leaves a corrupt file with a final name
(the prior pilot was observed mid-render as an unreadable `moov`-less MP4).

## Scene file

`scene.schema.json` is the contract; `render.py` also validates in-code with
plain-language errors (unknown type, missing chart bars, transition too
long, narration wpm out of range, caption too long…). One scene = one visual
idea + one narration line + one caption.

Types: `hook` `title` `statement` `map` `path` `process` `fognet` `chart`
`bignum` `timeline` `comparison` `document` `outro`.
`process` is the general flow diagram (nodes + travelling particles);
`fognet` is the pilot's topic diagram kept for that episode. `map` takes a
polygon + markers and always prints a "schematic, not to scale" note.

Per scene: `transition` (cut/crossfade/slide/wipe, enters over the previous
scene which keeps moving), `camera` (zoom 1.0–1.14 + pan over an overscanned
visual layer; headline/captions stay fixed, fog drifts at its own rate =
parallax), `word_timings` (optional, from a future TTS word-boundary track;
without it caption highlight follows beat fraction — approximate, labelled
as such).

Text animation: kicker pill pops, headline rises+fades, sub fades late,
chart bars/count-ups, timeline/comparison/document staggered reveals,
map outline draws itself then markers pulse. Captions: burned card + SRT,
word-progress highlight, font shrinks to fit — words are never dropped
(the pilot truncated captions to 2 lines silently). Latin/`²—/+%` words
fall back to DejaVu per word: Noto Sans Arabic lacks those glyphs and
rendered tofu in the pilot's chart units.

## Audio / voice

Existing voice approach, kept: narration is a file, not a queue.
`audio.voice_file` (relative to scene.json) is muxed and music ducks under
it (sidechain). **Set-but-missing voice file = hard error** (pilot silently
fell back to music). No voice file = original synthesized pad + synthesized
SFX hooks (`pop/whoosh/ding/thud/tick`, placed by scene+offset), stereo,
limiter; report says `PLACEHOLDER`. No fake voice, no sample libraries.
Music `mode:"file"` requires a `license` note in scene.json before publish.
There is still **no TTS on this VM** (no piper/espeak/edge-tts; verified
2026-12-22) — voice route remains an owner decision (see playbook).

## Kit audit summary (full table in playbooks/production-recipes.md)

Build-Up Shorts and Viral Shorts Toolkit carry **no LICENSE** → ideas only,
no code/prompts/assets copied. Build-Up needs HyperFrames/ElevenLabs/
Epidemic (paid/manual — excluded); Viral kits are prompt files targeting
edge-tts + headless Chrome (not installed). This template reuses only the
internal pilot renderer lineage (PIL + ffmpeg) plus those ideas: beat
structure, pop-in labels, one visual idea per beat, snapshot QA.
