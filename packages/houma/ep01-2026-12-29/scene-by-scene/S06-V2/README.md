# Houma EP01 Scene 06 V2 — localized tabletop prop continuity

Exact native picture 1188 frames, 1280×720 at 24 fps, 49.5 seconds; global [8348,9536). V1 was independent reviewer HOLD only for label standing ambiguously above shelf and phone appearing upright on narrow edge. V2 corrects both using original scene and cast rig: one label visibly flat supported on actual worktop, phone foreshortened into shallow perspective polygon aligned on wood with contact shadow, then physically lifted and tilted upright. Existing actual right arm is composited above tabletop during reach using the rig's actual evaluated limb transforms, not detached hands. Label foreshortening transitions with grasp and applies once. Approved original D075–D085 sound preserved and remuxed by parent. No new sound/music/TTS/spend.

Native patches [38,327), [341,469), [559,859); retain V1 [0,38), original caller closeup [327,341), exact approved S02 bike/Taher cutaway [469,559), and all later carry, setdown, bag retrieval, door and farewell [859,1188). V1 exact baseline picture included. All exact source dependencies, timeline/dry voices, baseline receipt and actual QA evidence included.

Replay from extracted directory:
`mkdir -p output-render actual; python render_hd.py 38 327; python render_hd.py 341 469; python render_hd.py 559 859; python assemble_verify.py`
Technical QA verifies every packet/native decoded frame against sources, retained frames bit exact vs V1, timestamps and random seeks. Independent actual viewing and owner approval required, no full episode assembly/publication.
