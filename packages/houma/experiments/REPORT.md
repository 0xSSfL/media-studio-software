# 2.5D Engine Investigation — verdict for Houma

**ADOPT techniques + directing, REJECT engine adoption.** Own-code benchmark proves depth-warp parallax camera + FG occlusion pass in Houma renderer at +9% CPU. External engine is real and capable but: custom no-sell licence conflicts commercial optionality, Blender 5+ vs local 4.2.8, hours-long Cycles renders, cast re-rig into Skia vector puppets would lose Director raster identity, Darija/RTL captions unproven, execution not approved/performed.

## Evidence
- Skill zip 5 files read fully (LICENSE/SKILL/directing/engine/short.py 286 lines), hashes in skill/. short.py pins commit 684de45f, downloads zip no checksum, pip unpinned, patches engine, Blender Cycles sets 50% + Skia characters sharp, resumable frame JPGs, draft every 3rd frame.
- Upstream static audit: upstream-audit.md (gh api text only, nothing cloned/executed). Real: pose3 skeleton + Skia bonecos + Eevee color/depth plates, depth occlusion, bokeh DOF, sun/contact shadows, IK, 20 expressions, blink/look-at, planted walk, camera path/shake/follow, FG wipe sprites, synth sound -14 LUFS, whisper word timing PT-hardcoded. Fake/limited: facial rotation 2D offsets, mouth amplitude no visemes, run=same gait faster, resumable partial, thumbnail not implemented, 1080x1920 hardcoded.
- Emu War supplied analysed full: emu/EMU-ANALYSIS.md + contact sheets. 720x1280 30fps 47.97s -14.1 LUFS, not 1080p; upstream model 40s differs.
- Directing transfer: directing-transfer.md (phrase-level Darija, no invented word times, ElevenLabs replaceable, autonomous QA gates).
- Benchmark: benchmark/REPORT.md + parallax vs baseline MP4s. 7s walk/handover/reaction/FG pole occlusion, 132ms/frame, 274MB RSS, +9% CPU, bitrate 7.6x cost.
- Obsidian: obsidian-note.md prepared, NOT vault-written (Dropbox access GAP), suggested Knowledge/Domains/media-production/.

## Licence/security
Monetized/client videos allowed, modify/share free with credit github.com/paullabs, notice stays, selling material whole/part as product/course/skill/plugin/model forbidden. Isolated adapter for Houma videos legally plausible with credit; integrating into sellable core NOT compatible — clean-room techniques only. Story files are arbitrary Python by design; no shell/pickle/eval found; whisper model download; rmtree paths. No execution performed; Blender5 benchmark requires owner approval + isolated env.

## Houma integration plan (next production)
1. Renderer camera v2: depth-warp parallax + FG pass (proven), motivated moves only.
2. Directing gates: joke frame proof stills, last-second scene check, occlusion/contact checklist, angle change per line.
3. Diegetic numbers/prices, FG wipe transitions (door/bus/laundry), grade shifts.
4. Keep P0 fixes first: identity, prop contact generalisation, inserts, montage, voice ear. Camera does not fix 5.5/10.
5. Park own Blender 3D sets pending owner eye on benchmark; Three reference; Skia reject; Sculta/Bob GAP.
