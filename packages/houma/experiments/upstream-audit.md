# Static audit — paullabs/historias-em-codigo @ 684de45

- **Repo / pin:** `paullabs/historias-em-codigo`, commit `684de45f493fdefe72446da9e629aa25aa410715` ("Histórias em código 1.0.0", 2026-12-22).
- **Method:** static text read only, via `gh api` raw contents at the pinned ref. **Nothing was cloned, checked out, downloaded to disk, unpacked, installed, imported, built, tested or executed.** Binary assets (`.webp` textures/transition sprites, `.ttf`, images) were listed in the tree but not inspected visually; all quality/timing claims below are therefore *code-plausibility*, not verified output.
- **Path shorthand:** `S/` = `skills/historias-em-codigo/`, `M/` = `S/motor/`, `mod/` = `S/modelos/`. Line numbers are at the pinned commit.
- **Files inspected:** `LICENSE`, `README.md`, `S/SKILL.md`, `S/referencias/PADRAO.md`, `S/referencias/PECAS.md`, `M/requirements.txt`, `S/historia.py`, `M/ator.py`, `M/ator25.py`, `M/pose3.py`, `M/bonecos.py`, `M/elenco.py`, `M/camera.py`, `M/cena3.py`, `M/compoe.py`, `M/monta.py`, `M/legendas.py`, `M/voz.py`, `M/kit.py`, `M/lente.py`, `M/ajuda.py`, `M/fx.py`, `M/continua.py`, `M/ruins.py`, `M/som/som.py`, `M/som/sons.py`, `M/sint.py`, and `mod/{simples,emus,otis}/{plano,mundo,cena2d}.py` + `mod/*/som/cena.py` (+ simples roteiro/legendas/tempo). A grep sweep over all `.py/.md/.txt/.json/.js/.html` blobs was done for subprocess/network/pickle/eval-type patterns.

## Verdict in one paragraph

This is a real, substantial, hand-tuned 2.5D engine — not a mock-up. A 3D skeleton (`pose3.py`) drives a flat Skia-vector character (`bonecos.py`) that is composited per-frame over Blender Eevee background plates with a matching 16-bit depth plate, giving depth occlusion, post DOF, projected/contact shadows and fake 2D relighting. Camera, walk/run, facial expressions, eye/head look-at, hand targets, foreground-wipe transitions, synthesized music/SFX, voice-driven word captions and mouth amplitude are all genuinely implemented in code. The limits are equally clear: it is hard-wired to vertical 1080×1920 @30fps, Portuguese voice/captions, one locked stick-figure style, manual per-scene Python authoring (no data-driven scene format), fake/clamped facial rotation, single-depth-per-sprite occlusion, no thumbnail feature, and only *partial* resumability. Licence permits monetized/client videos and free sharing with credit, but forbids selling the material (whole or part) as a product/course/skill/plugin/model — that last clause is the binding constraint for any Houma "core" reuse.

---

## 1. Architecture (how a film is made)

Pipeline, orchestrated by `S/historia.py:84-96` (`verificar|nova|voz|som|prova|rascunho|final|medir`):

1. **Authoring = 4 Python files per story** (`S/SKILL.md:22`): `plano.py` (clips/camera/transitions), `mundo.py` (Blender places), `cena2d.py` (characters), `som/cena.py` (music/SFX), plus `roteiro.tsv`. `historia.py nova` copies a modelo tree (`historia.py:56-59`).
2. **Background plates:** `historia.py:46-55` shells out to Blender headless running `M/cena3.py`, which imports the story's `plano`+`mundo`, builds the scene, keyframes the camera from the same `camera.py` math, and renders color plates `q####.png` then a depth plate `z####.png` (`cena3.py:1-3,13-14,22-34`).
3. **Compositing:** `M/compoe.py:13-25` loads plate+depth, applies texture sharpening/aerial perspective, calls the story's `cena2d.<clip>(Q,q)` to draw 2D actors/FX, then lens DOF from depth (`compoe.py:22-23`), vignette/grade. Multiprocess per frame (`compoe.py:40-43`).
4. **Assembly:** `M/monta.py:27-48` stitches clips, applies transitions + captions + grain, pipes raw frames to FFmpeg (libx264, crf 16 default, AAC 256k, faststart) (`monta.py:45`).
5. **Voice/sound:** `M/voz.py` transcribes a recording for word timing + mouth envelope; `M/som/som.py` synthesizes music/SFX, ducks under voice, normalizes to −14 LUFS, writes `som/mix.wav` (`som.py:59-70`).

Scales: `prova` = few frames at 40% plate / 0.5 composite into a contact sheet `prova.jpg` (`historia.py:60-69`); `rascunho` = 50% plates, 8 samples, half-size film; `final` = 75% plates, 16 samples, full 1080×1920 (`historia.py:96`). Note final plates are rendered at 75% and upscaled in composite (`compoe.py:14`), a deliberate speed/quality trade.

## 2. Implemented vs claims, feature by feature

### 2D character in 3D world — IMPLEMENTED (genuinely 2.5D)
- Character is a Skia vector drawing, unit = head diameter (`bonecos.py:1-2`); skeleton is 3D numpy (`pose3.py:1-2`); `ator25.py:1-2` states the design honestly: flat stroke, skeleton only decides joint screen positions, front/back ordering, front/side/back view.
- Head is a camera-facing card that never foreshortens ("cabeça segue redonda mesmo com a camera no alto", `ator25.py:5-9`, tilt clamped by `tombo=13°`). Body/limbs are projected from 3D joints (`ator25.py:20-42`).
- Background is real Blender geometry (Eevee, motion blur shutter .36, shadow ray count 2: `cena3.py:11`; scene setup `kit.py:11-23`), with procedural sets/props in `kit/paisagem/natureza/industria/paris/joias/pecas3` (catalogued `PECAS.md:62-78`) and `.webp` sky/texture plates (`kit.py:57-59`).
- Claim "personagem 2D em mundo 3D… cenário feito no Blender, também por código" (`README.md:18`) is accurate. Claim "sem gerador de vídeo e sem comprar crédito" (`README.md:3`) is accurate for the engine; the *workflow* still assumes an LLM agent authoring scenes (`README.md:24,52`) and a human voice recording (`SKILL.md:21`).

### Drawing / compositing — IMPLEMENTED, sophisticated
- `ator.py:50-92` `sprite()`: renders the Skia drawing to an RGBA buffer, then (a) projects a sun shadow of the sprite alpha onto the ground plane with perspective warp, depth-gated so it only darkens ground-height pixels (`ator.py:58-71`); (b) contact shadow under feet (`ator.py:72-80`); (c) fake volume: edge-darkening on the shadow side + warm rim on the light side derived from alpha (`ator.py:83-86`); (d) depth-occlusion alpha cut against the plate depth (`ator.py:88`); (e) writes character depth into the DOF depth buffer (`ator.py:91`).
- Paint order far→near (`ator.py:182-186`); arm layering behind/body/front by computed z (`bonecos.py:439-446`, `ator25.py:34-36`).
- Post: unsharp/texture (`compoe.py:5-6`), aerial perspective by depth (`compoe.py:20`), bloom-ish `florada`, vignette, color gain (`compoe.py:21-25`), film grain in assembly (`monta.py:37`).

### Poses / gestures — IMPLEMENTED, keyframe-dict authoring
- Per-frame pose keys: hands `E/D`, body yaw `r`, side lean `inc`, forward lean `fr`, chest twist `to`, head `cab/v/s`, crouch `ag`, jump `pula`, ramp frames (`PECAS.md:21-30`; engine `pose3.py:44-62`).
- All channels pass through a 2nd-order spring (`mola`, anticipation/overshoot/settle: `pose3.py:8-14`, applied `pose3.py:59-62`), so gestures are not linear tweens. Acceleration lean, breathing, tremble (`treme`) added procedurally (`pose3.py:63,109-114`).
- Two-bone IK for elbows/knees with pole direction and anti-hyperextension (`pose3.py:22-26,143,154`); hands are pushed out of torso/head volumes (`pose3.py:148-151`); hip drops so a planted leg can reach (`pose3.py:125-130`).
- Crowds: `turma()` with per-person rhythm, party jumps, and automatic removal of anyone who would block the lens (`ator25.py:66-87`); emu flock equivalent `bando` (used `mod/emus/cena2d.py:44`).

### Facial expressions / rotation / eyes — IMPLEMENTED but deliberately fake
- 20 named expressions, exactly as claimed (`README.md:18`): `neutro…ordem` in `pose3.py:27-31` (duplicated `ator.py:31-35`), each = eye type + mouth type + brow height/angle per side; combinable (`dict(c='bravo',b='dentes')`, `PECAS.md:32`).
- Face parts are separate vector pieces: 11 eye types (`bonecos.py:51-67`), brow wedge (`bonecos.py:68-71`), ~17 mouths incl. voice-driven `falo`/`grito` (`bonecos.py:72-102`), assembled in `rosto()` (`bonecos.py:104-118`). Expression change is a hard cut + spring rebound + 1-frame blink (`pose3.py:84-94`); auto-blink scheduler (`pose3.py:74-75`).
- **Rotation is not a rotating head.** Yaw/pitch of the 3D head joint are compressed into small 2D offsets: `vira` clamped ±0.20, `sobe` −0.10..+0.15 (`ator25.py:24-27`); beyond ~112° yaw it flips to a "back of head" mode (`costas/nuca`, face hidden: `ator25.py:26`, `bonecos.py:385-387`); eye separation shrinks with |vira| (`bonecos.py:106`). Profile/three-quarter realism should not be expected — it reads as front / slight-turn / back.
- **Eye look-at:** `olhar=[(frame, world_point|None)]` computes head yaw/pitch to target, spring-smoothed (`pose3.py:64-71`), head compensates body lean (`pose3.py:139-140`); pupil offset `g` is part of expression state (`bonecos.py:58-61`). Claim "o olho vai primeiro, a cabeça depois" (`SKILL.md:41`, `PADRAO.md:42`) is only approximately in code: brow/gaze springs are faster than head spring (`pose3.py:71,74`: gaze f=4.2 vs head-look f=2.4), but there is no explicit 4–6 frame eye-lead offset.
- Mouth sync is amplitude envelope only (RMS per frame, `voz.py:27-28`), applied when expression is `fala/grita` inside a `fala=(q0,q1)` window (`pose3.py:93`). No visemes/phonemes.

### Hands / props — IMPLEMENTED as callbacks + pinning, no prop system
- Hand targets in head-units, 2- or 3-component (`pose3.py:33-36`); glove hand with finger fan, open amount driven by hand speed/raised state (`bonecos.py:318-331`, `pose3.py:154`).
- Hand pinning to a world point: `liE/liD` functions blended by `wE/wD`; body leans toward a far pinned hand (`pose3.py:134-138,153`). Used e.g. both hands on a phone (`mod/otis/cena2d.py:178-179`, `liD=TQ`/`liE=TQ`).
- Props are hand-drawn Skia callbacks in three layers `tras/meio/frente` (behind body / over body / over face) (`ator25.py:40-41`, `bonecos.py:436-446`), e.g. rifle (`mod/emus/cena2d.py:30,33`), axe through both hands with behind-body detection (`mod/otis/cena2d.py:9-12,41`), hammer/box/phone (`mod/otis/cena2d.py:94-105,173-179`). There is **no generic prop library, grasp solver or prop registry** — each prop is bespoke drawing code per story. 3D props exist separately in the Blender kit (`PECAS.md:73`).

### Walk / run — IMPLEMENTED, speed-derived
- Path keys `(frame,(x,y[,z]))` or a function of frame (`pose3.py:47-50`); heading auto-turns toward travel direction, blends back to authored yaw when stopped (`pose3.py:52-56`).
- Stride length interpolates with speed (0.80→2.5 head-units over 0→4 m/s), phase integrates distance/stride so feet don't skate by construction (`pose3.py:57-58`); planted foot is world-locked during stance, heel→flat→toe pitch, swing lift grows with run factor `cor` (speed >2.0 m/s) (`pose3.py:95-101`); hip bob/sway/counter-rotation, arm swing suppressed when hands are posed (`pose3.py:112-114,147`). Modes: `passo|livre|sentado|fixo` (`pose3.py:118-123`).
- Demonstrated in modelos: soldiers/emu walk-offs (`mod/emus/cena2d.py:138-140`), truck chase with actors riding a moving base (`mod/emus/cena2d.py:118-133`, `ator25.py:16-19`), workers walking on a platform (`mod/otis/cena2d.py:51-53`). No run-specific authored example was verified beyond the `cor` mechanics; running is the same gait sped up with longer stride/higher lift, not a distinct run cycle.

### Camera / focus — IMPLEMENTED, a strong point
- Camera keys `(frame, pos, target, lens_px, curve[, roll])` (`camera.py:1-4`); continuous path = linear keys + Gaussian time-filter, extrapolated beyond first/last key so it never fully stops (`camera.py:33-41`); handheld micro-motion on position+target (`camera.py:21,44`), impact shake `treme` (`camera.py:45-47`), follow offset `segue` (`camera.py:48`), ground clamp (`camera.py:53`), roll (`camera.py:54-56`).
- Same math drives Blender camera (lens converted `f*36/1080`, quaternion keys: `cena3.py:15-22`) and 2D projection (`ator.py:10`), so plates and characters agree.
- Focus distance `fo` is authored per clip and smoothed (`camera.py:54-55`); DOF is **post**, not Blender: disc-kernel bokeh from the depth plate, foreground bleed, highlight boost (`lente.py:1-24`), applied in `compoe.py:22-23` with aperture scaled by focus distance. Characters participate via written depth (`ator.py:91`) but as one flat depth per sprite.
- `medir`/`continua.py` measures screen-space motion at focus depth and reports min/median/max px/frame (`continua.py:1,7-15`) — it *reports*, it does not enforce; "a câmera nunca para" (`SKILL.md:40`) is a design rule + measurement, not a guarantee. Note `continua.py:3-5` with no argument tries four hard-coded local story folders (`h1_emus`…) that are not in the repo — leftover from the author's workspace.

### Lighting / shadows / depth / occlusion — IMPLEMENTED (mixed real + fake)
- 3D: Eevee shadows on (`kit.py:15`), one SUN (`kit.py:44-48`) + point lights with optional shadows (`kit.py:49-50`), sky environment for camera vs 2-color ambient for lighting (`kit.py:24-36`), per-clip sun direction/tones (`mod/emus/plano.py:22`, `mod/otis/plano.py:21-28`).
- 2D character does **not** receive Blender light/shadow: it gets fake rim/shade from alpha (`ator.py:83-86`), a projected alpha sun-shadow + contact blob (`ator.py:58-80`, `ator25.py:51-58`), and crowd color-recession (`apaga`, `ator25.py:43-46`). A 3D object cannot cast a shadow *onto* the character, and the character's shadow is a warped silhouette, not ray-traced.
- Depth plate: log-encoded View-Z, 16-bit BW, half resolution, shadows/motion-blur off (`cena3.py:28-34`); decoded in `compoe.py:16`. Occlusion = per-pixel depth test of the whole sprite against plate depth with a 6 cm feather (`ator.py:88`). Consequences: a foreground 3D object correctly cuts the character, but character-vs-character occlusion is painter's order only (`ator.py:182-186`), and a character straddling a depth edge (one arm behind a post, body in front) cannot split — the sprite has one reference depth `m.z`.

### Transitions — IMPLEMENTED, but pre-rendered sprites, not scene objects
- `EMENDAS=[(from,to,frame,(dx,dy),object)]` (`PECAS.md:82-85`); camera gets a lateral "run-up" on both sides of the cut (`camera.py:57-61`).
- The wipe itself in `monta.py:9-21` composites a **pre-rendered `.webp` sprite sequence** (`M/passa/<obj>_h|_v/p00..p16.webp`, 17 frames, ±8 around the cut) blurred as if near-lens, and masks old/new clip by the sprite silhouette. Objects: tronco/trigo/caixotes/sacos/barris/coluna/cortina/trelica/poste/viga/tijolo (tree listing; `mod/simples/plano.py:25-27`). So "um objeto que passa rente à lente" (`SKILL.md:42`) is visually true but the object is a baked asset, not geometry in either scene — new transition objects require baking new sprite sets (no baker for `passa/` was found in the inspected files).
- A second transition, `portal` (camera dives into a picture/window; next scene perspective-warped inside it), is implemented (`monta.py:22-26`) but **not used by any of the three modelos** (all their EMENDAS are object wipes: `mod/emus/plano.py:27`, `mod/otis/plano.py:30`, `mod/simples/plano.py:27`).

### Sound — IMPLEMENTED, fully synthesized
- No audio samples: instruments (`pizz,baixo,banjo,assobio,fagote,celesta,arco,bumbo,caixa_,timpano…`, `sint.py:50-125`) and SFX (`baque,passo,madeira,tinido,pop,vento,motor,aplauso,vapor,tiro,explode…`, `som/sons.py:6-86`) are DSP-synthesized; convolution reverb from generated IRs (`sint.py:127-143`).
- Mix: voice/music/SFX/ambience loudness-staged, music ducked spectrally + broadband under speech, per-phrase background reduction to ≥8.5 dB voice-over-background, impact ducking `PANCADAS`, camera-wind noise from a camera-speed track, true-peak limiter, −14 LUFS target (`som.py:56-70`). This matches `PADRAO.md:49-53`.
- Per-story score is authored code: `efeitos(X)` placing SFX by frame + `musica(Mu)` on a beat grid (simples 120 BPM `mod/simples/som/cena.py:13-21`; emus fanfare `mod/emus/som/cena.py:1-3,28`; otis ragtime→suspense `mod/otis/som/cena.py:1-3,21`). No TTS, no music generation model — a human (or agent) writes the notes.

### Captions / word timing — IMPLEMENTED, Portuguese-specific
- `voz.py:8-16`: faster-whisper (`small`, int8, `language='pt'`, word timestamps, script as initial prompt) or `mlx_whisper` large-v3-turbo on Mac. Script words are aligned to heard words by edit-distance DP (`legendas.py:16-31`), grouped 1–3 words with a Portuguese glue-word list (`legendas.py:7,32-39`), written as frame ranges (`voz.py:20-25`).
- Rendering: Archivo Black, white + black stroke, centered, baseline y=1376/1920, pop-in scale rebound (`legendas.py:53-58`, `monta.py:38-42`), matching `PADRAO.md:44-47`. `--limpo` removes captions+sound (`historia.py:80`).
- Caveats: language is hard-coded `pt` (`voz.py:11,13`) and glue words/normalization are Portuguese (`legendas.py:6-7`) — Darija/Arabic/French narration would need code changes and re-validation; alignment quality depends on Whisper hearing the script; modelos ship pre-baked `legendas.tsv`/`tempo.json` (e.g. `mod/simples/som/legendas.tsv:1-12`) but **no voice recording**, so modelo films render silent unless the user records (`historia.py:81`).

### Resumable render — PARTIAL (plates yes, composite/assembly no)
- Blender plates: existing `q/z` PNGs >2 KB are skipped (`cena3.py:8-10`); black-material defect frames are detected, deleted and re-rendered up to 5 rounds (`historia.py:46-55`, `ruins.py:8-13`). Re-running `final` therefore resumes the expensive plate stage — claim "o render continua de onde parou" (`README.md:62`, `historia.py:14`) is true for that stage.
- But compositing re-does **every** frame of every clip on each run (no skip in `compoe.py:39-43`; `historia.py:75-78` always calls it), and assembly re-encodes the whole film (`monta.py:44-48`). `--so CENA` deletes that scene's plates to force redo (`historia.py:72-74`); there is no per-frame composite cache, no hash/invalidation if `cena2d.py` changed but plates didn't (stale-plate risk is manual), and `prova` wipes its folder each time (`historia.py:62`).

### Thumbnail — NOT IMPLEMENTED
- No thumbnail/cover/poster generation anywhere in the inspected code or docs (grep for thumb/capa/miniatura/poster/cover over `.py/.md` found only a hat function named `capa`). Closest is the `prova.jpg` contact sheet (`historia.py:67-69`). Any Houma thumbnail step must be built separately.

### Cast / scenes claims
- "37 personagens" (`README.md:18`): static count gives **36** usable entries after `elenco.py:79` pops 8 base entries (base 15 in `bonecos.py:350-366` + 9 in `bonecos.py:449-462` + 15 in `elenco.py:45-61` + 5 in `elenco.py:63-67` − 8 popped = 36; `guarda`/`dumont` are overwrites, `elenco.py:77-78`). Off-by-one vs claim, immaterial but shows counts are marketing-rounded. Several entries are near-duplicates (recolored suits/hats).
- "20 expressões" — exact (above). "Cenários, câmera, legenda, música e duas histórias inteiras" (`README.md:18`) — true: otis+emus are complete 1200-frame (40 s) authored films (`mod/otis/plano.py:2`, `mod/emus/plano.py:2`) plus the 270-frame `simples` starter (`mod/simples/plano.py:4`).
- Timing claims (6-frame proof ≈30 s, 9 s draft ≈3 min, 40 s final ≥1 h on Apple-silicon MacBook, `README.md:62`) and "testado no Mac; Windows/Linux não testados" (`README.md:64`) are **unverified by this audit** (no execution). Disk: ~5 GB per 40 s film while rendering (`historia.py:35`); `SKILL.md:56` warns ready sets take GBs.
- Style lock: `SKILL.md:10` instructs agents not to change engine/stroke/caption/light without being asked; `PADRAO.md` is a measured spec (head 16–18% of frame, lens 1000–1500 px, caption baseline, etc.). This is a *single-format* engine, not a general animation framework: 1080×1920/30 fps is hard-coded across `kit.py:6,13`, `ator.py:10`, `compoe.py:14`, `monta.py:6,45`, `legendas.py:5,58`.

## 3. Dependencies / versions

| Dep | Requirement | Evidence |
|---|---|---|
| Python | ≥3.10 (checked); venv advised | `historia.py:28`, `SKILL.md:18` |
| Blender | **≥5.0 enforced** by `verificar`; authored against **5.2**; README says "Blender 5" | `historia.py:30-31`, `kit.py:1`, `README.md:29`. Eevee API use (`shadow_ray_count`, `use_raytracing`, etc., `kit.py:15-18`, `cena3.py:11,31`) is version-sensitive; some sets are try/except-guarded, most are not. Blender 4.x will be rejected by the checker and likely break on API differences. |
| FFmpeg | system binary on PATH (encode + voice decode) | `historia.py:32`, `monta.py:45`, `voz.py:7` |
| Python pkgs | `skia-python>=138, numpy>=2.0, scipy>=1.13, opencv-python>=4.10, soundfile>=0.12, pillow>=11, faster-whisper>=1.1` — lower bounds only, no pins/hashes | `M/requirements.txt:1-7`; checker only tests importability of 6 (`historia.py:33-34`) |
| Optional | `mlx_whisper` CLI (Mac) — **not** in requirements | `voz.py:13`, `historia.py:34` |
| Whisper model | `small` default, `WHISPER` env override; mlx path fixed `mlx-community/whisper-large-v3-turbo` | `voz.py:11,13` |
| GPU | "placa de vídeo razoável; Mac Apple serve" — Eevee plates are the bottleneck | `README.md:24` |
| Claude paid plan | Workflow assumption, not a code dependency; engine itself is plain Python+Blender | `README.md:24`, `SKILL.md:8` |

No lockfile, no CI/tests found in tree; reproducibility rests on lower-bound requirements + Blender 5.x.

## 4. Security / safety risks (static)

**By design, running a story = running arbitrary Python.** This is the dominant risk and must be treated like executing untrusted code if stories/skill come from elsewhere:

- `historia.py cenas()` imports the story's `plano.py` in a subprocess (`historia.py:41-44`); Blender imports `plano`+`mundo` (`cena3.py:2-3,13`); compositing imports `plano`+`cena2d` (`compoe.py:3-4`); sound `exec_module`s `som/cena.py` (`som.py:52`). Any of those files can do anything the user account can.
- One real `exec()`: `elenco.py:70-76` takes the source of its own `farda`/`quepe` functions via `inspect.getsource`, string-replaces colors, and `exec`s it to create red variants. Input is its own code (not external data), so risk is fragility (source must be retrievable; breaks if packaged/minified), not injection — but it will trip security scanners and should be replaced in any Houma fork.
- `__import__('fontes')` in `legendas.py:55` and `pecas3.py:54` — benign dynamic import of a sibling module.

**Subprocess:** list-form everywhere, no `shell=True`, no `os.system` found. Call sites: Blender version/render (`historia.py:30,50`), `ruins.py`/`compoe.py`/`monta.py`/`voz.py`/`som.py`/`continua.py` re-invocations (`historia.py:42,53,64,76,79,92-94`), FFmpeg encode pipe (`monta.py:45`), FFmpeg decode + `mlx_whisper` (`voz.py:7,13`). Risks are the usual ones: `BLENDER` env var and PATH lookup decide which binary runs (`historia.py:19-22`); story/clip names flow into file paths unsanitized (clip names from `plano.CLIPES` become directories, `historia.py:74`, `compoe.py:28`), so a hostile `plano.py` is already code-exec anyway.

**Network:** no network calls in the Python code (grep: no urllib/requests/socket/http.client; JS editor has only download-via-blob and links). **Implicit network via dependencies:** faster-whisper/mlx_whisper will download model weights on first use (`voz.py:11,13`) — model name is env-controllable (`WHISPER`), so a poisoned env can point at an arbitrary HF model. Voice audio itself is processed locally.

**Serialization:** no `pickle`/`marshal`/`eval` found. State is JSON/TSV/PNG/WAV (`voz.py:25-28`, `ruins.py:10-12`).

**Destructive / overwrite:** `shutil.rmtree` of `<story>/_prova` and of `--so` scene plate folders (`historia.py:62,74`) — path is derived from the user-supplied story folder, so pointing it at the wrong folder deletes `_prova`/scene subfolders there; `ruins.py:12` deletes plate PNGs it judges defective; FFmpeg `-y` overwrites output MP4 and temp WAV (`monta.py:45`, `voz.py:7`); `nova` refuses existing folders (`historia.py:58`). No confirmation prompts in code (the ✋ gates are agent-workflow instructions in `SKILL.md:16-25`, not enforced).

**Resource:** multiprocess compositing (default up to 8, `historia.py:85`), 10-process assembly (`monta.py:46`), GBs of plates (`historia.py:35`) — a hostile or buggy scene can exhaust disk/RAM/GPU; no quotas/timeouts.

**Assets:** `.webp` textures/sprites and Archivo Black `.ttf` are binary blobs not audited here; font is SIL OFL 1.1 (`LICENSE:15`, `M/fontes/OFL-ArchivoBlack.txt`). Texture/sky provenance is not documented in inspected files — relevant if redistributing.

## 5. Licence — exact terms and what they mean for Houma

Custom licence, **not** MIT/Apache/CC. Full text is 15 lines (`LICENSE:1-15`); operative clauses:

- **You may, free of charge:** (1) "usar este material para fazer vídeos, inclusive em canais monetizados e para clientes" — use the material to make videos, **including monetized channels and for clients** (`LICENSE:5`); (2) "estudar, modificar e adaptar" — study, modify, adapt (`LICENSE:6`); (3) "compartilhar o material, original ou modificado, de graça e com crédito para github.com/paullabs" — share the material, original or modified, **for free and with credit** (`LICENSE:7`).
- **You may not:** (1) "vender este material, inteiro ou em parte, como produto, curso, skill, plugin ou modelo" — sell this material, **in whole or in part, as a product, course, skill, plugin or model** (`LICENSE:10`); (2) remove the notice from copies (`LICENSE:11`).
- As-is, no warranty; you are responsible for stories/voices/images you use (`LICENSE:13`). Third-party components keep their licences; Archivo Black is OFL 1.1 (`LICENSE:15`). README restates: "Uso livre para os seus vídeos, inclusive com monetização. Não pode ser vendido." (`README.md:70`).

Interpretation for Houma (plain reading, not legal advice):

| Use | Allowed? | Why |
|---|---|---|
| Produce Houma videos with engine/cast/sets, publish monetized | **Yes, explicitly** | `LICENSE:5` |
| Client videos made with it | **Yes, explicitly** | `LICENSE:5` |
| Modify/adapt engine, cast, style for Houma (internal fork) | **Yes** | `LICENSE:6` |
| Share original or modified material free, with credit + notice kept | **Yes** | `LICENSE:7,11` |
| Sell the engine/fork, in whole **or in part**, as product/skill/plugin/model/course | **No** | `LICENSE:10` — this kills any "sell/license the Houma studio core" plan if the core contains this material |
| Paid distribution of a modified version (even with credit) | **No** (sharing must be "de graça") | `LICENSE:7,10` |
| Remove/replace copyright notice | **No** | `LICENSE:11` |
| Sublicense, patent/trademark grant, warranty | **Not granted / none** | silent; `LICENSE:13` |

Ambiguities to resolve before relying on it commercially beyond videos: (a) whether embedding the engine inside a larger paid *service* (not sold as product/skill/plugin) is "vender este material… em parte" — the client-video clause suggests services producing videos are fine, selling the tool is not; (b) whether outputs (videos) need credit — credit is required for sharing *the material*, not stated for videos, but crediting is cheap insurance; (c) "material" scope includes modelos, textures, sprites, prompts and docs, not just code. If Houma's long-term plan includes a sellable/licensable core (platform-independence goal), this engine can be a **production tool and reference**, but the sellable core must be clean-room/original or separately licensed — get written permission from paullabs or keep this code out of anything sold.

## 6. Fit / gaps for Houma (2.5D investigation)

**Strong, reusable as-is (for video production):** depth-plate compositing with occlusion+DOF+projected shadows; spring pose system with IK, planted-foot walk/run, look-at; expression set with rebound/blink; continuous camera with focus authoring + motion measurement; foreground-wipe transitions with camera run-up; synthesized score/SFX with voice ducking and −14 LUFS; proof-sheet → draft → final workflow with per-scene redo.

**Must change / build for Houma:**
1. **Language:** Whisper `pt` + Portuguese caption glue (`voz.py:11`, `legendas.py:7`) → Darija (Arabic script captions, RTL shaping in PIL/Skia, glue words, alignment) is unproven work, not a config tweak. TTS voice file can be fed to `voz` (any ffmpeg-readable file), but word timing on Darija TTS needs validation.
2. **Format lock:** 1080×1920/30fps and caption baseline hard-coded; horizontal/long-form needs a sweep of constants (`kit.py:6`, `ator.py:10`, `compoe.py:14`, `monta.py:6`).
3. **Cast/style:** one stick-figure family; new characters = new Skia drawing functions + elenco entries (`PECAS.md:36-45`). Facial rotation is fake/clamped; no profile acting.
4. **Authoring model:** scenes are Python code, not data — good for agent authoring, bad for validation, diffing, resumable invalidation, or non-programmer editing. No schema, no tests.
5. **Missing:** thumbnail, viseme lip-sync, generic props, character-vs-character depth, shadow *receiving* on characters, composite-stage resume/cache, transition-sprite baker, Windows/Linux validation (author says untested, `README.md:64`).
6. **Licence ceiling:** monetized videos yes; sellable core no (Section 5).

**Recommended next step (separate, owner-gated):** a small *executed* benchmark on this machine (Blender 5.x availability, `simples` proof frames, timing, Darija-caption spike) — this audit deliberately did not run anything, so render correctness, speed and visual quality remain unverified.
