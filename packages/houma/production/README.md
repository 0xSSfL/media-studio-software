# Houma production — renderer v2, Phase C + EP2

Episode: **EP2 «المفتاح عند كلشي إلا مولاه»** (`../story/SCRIPT-EP2.md`).
Cast locked (Director), no redesign. Inputs: `../AUDIT.md`,
`../DEFECT-REGISTER.md`, `../BIBLE.md`, `../assets-v2/` (layered parts +
manifest), `../environments/` (clean plates), `../baseline/` (old proof).

## Reproduce

```bash
cd production
python3 make_voices.py     # per-line temporary stems -> voice/ (skips existing)
# foreground chunk render (background workers get killed/OOM here):
python3 episode.py chunk ep2 0 562 out/seg-ep2/c0.mp4   # ... 8 chunks of 562
python3 episode.py assemble ep2 out/seg-ep2/c*.mp4      # master + 720 + SRT
python3 episode.py chunk phasec 0 621 out/seg-phasec/c0.mp4
python3 episode.py chunk phasec 621 1241 out/seg-phasec/c1.mp4
python3 episode.py assemble phasec out/seg-phasec/c0.mp4 out/seg-phasec/c1.mp4
python3 extras.py          # thumbnails + before/after sheet+video
python3 episode.py timing  # beat timings
python3 episode.py stills 19 53 90   # self-check frames -> stills/
```

## Renderer v2 (`renderer.py`) — defect fixes

- **H-01/H-02 P0** Hassan has free IK arms/legs like the cast; crate is a
  detachable prop carried one-handed or set down; no `hassan` special case.
- **H-03** Expression heads from ~500px assets-v2 layers (was ~180px
  upscaled); no sharpening. Face = head-base + brows/eyes/mouth layers.
- **H-05/H-06** Limb torso-stubs masked to the bone capsule so rotation
  never reveals a cut; far arm behind torso, near arm over; 2-bone IK to
  gesture/grip targets, no angle quantisation.
- **H-07** Walk: stance foot world-fixed while body travels (planted, no
  slide), swing foot arcs with lift, arm swing opposite legs, lean+bob.
- **H-08/09/10/11 P0** Bag/crate/drawer/tea/key anchored to the rendered
  grip point of the grip hand (same side asserted by construction), grip
  hand redrawn over prop for occlusion; no grip dot; bag hangs above ground.
- **H-14** No cart in EP2 (script has none); cart-hand defect class covered
  by the same grip system (crate/drawer/bag). Not claimed as cart proof.
- **H-15/16/17 P0** Clean plates only: no baked/duplicate cart, real
  doorway (plate 03), no mirrored plate, no clone patch.
- **H-18** Character height by ground depth per staging table.
- **H-20** Contact shadow sprite offset lower-left (sun upper-right).
- **H-21/H-22** Listeners: closed mouth, blink (drawn arcs), head turn +
  gaze to speaker, nod on reaction beat, breathing bob. Speaker mouth
  openness from the actual stem RMS envelope, continuous.
- **H-23** Varied cinematography: 4 plates, wide/medium/close/OTS/low,
  drawn inserts (cap, lock, drawer top-down, blank label, clock, palm),
  one slow push-in saved for the emotional beat; no two identical
  framings in a row in dialogue.
- **H-24** Phrase captions, RTL, punctuation preserved (… shown as ...
  because the font lacks the glyph), safe area above feet; synth
  ambience/SFX/music bed (own generation only, `audio_synth.py`).

## Voice (temporary, modular)

Existing built-in TTS (`/opt/hatch/bin/tts`, `--language ar`), per line,
per character, separate stems in `voice/<line>-<speaker>.mp3`:
Amin Helio, Souad Aria, Hassan Husky Campfire, Taher Wise Lighthouse.
Replace any stem with an ElevenLabs take of the same filename and rebuild;
timing re-derives from stem durations. `TIME_SCALE=0.86` atempo (pitch
preserved) for comedy pace. Darija pronunciation NOT ear-verified here —
owner ear required; voices are timing placeholders, not a lock.

## Outputs (`out/`)

- `ep2-1080x1920.mp4` master (30fps) + `ep2-720x1280.mp4` lightweight + `ep2.srt`
- `phasec-1080x1920.mp4` representative-scenes compilation + 720 + SRT
- `before-after-1080x1920.mp4` + `before-after-sheet.jpg` (same cast)
- `thumb1/2/3-*-1080x1920.jpg` + `thumbnails-mobile-sheet.jpg`
- `stills/` self-check frames; `seg-*/` render segments (disposable)

Titles to test with thumbnails:
1. «تسد عليا! بالبيجامة قدام الباب» (thumb1, recommended)
2. «40 مفتاح... وحتى واحد ما خدام؟» (thumb2)
3. «المفتاح كان عندو من الأول؟» (thumb3, spoiler-teasing)

## Economics log

See `ECONOMICS.md`. Cash $0 (built-in TTS, local render, synth audio).
Independent QA is a separate later step; self-check frames in `stills/`.
