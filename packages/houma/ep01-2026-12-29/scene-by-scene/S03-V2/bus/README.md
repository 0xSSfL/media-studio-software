# Houma S03 Bus V2 — owner-directed removal of unnecessary parcel interaction

Scope: [0,656) picture frames, 24fps, native 1280x720 produced on 2560x1440 source stage. Workshop arrival [656,728) remains separate and untouched. Owner explicitly rejected parcel and all interaction as meaningless. Remove the parcel completely, and keep Amin naturally standing near an unrelated seated passenger, retaining the established actual phone dialogue.

Scene changes:
- No parcel asset loaded or drawn; all assisted hand-off gestures removed.
- Seated extra's open hands rest on his lap and adjacent cushion. Distinct clean-shaven design, clothes, sitting proportions, and rear cartoon passengers preserved.
- Amin's hand stays on support rail, shoes and bag constant, body calm. His other hand holds phone continuously; after D043 it lowers and is raised to read the already-existing reminder. No added actions, props, dialogue or story.
- Exact old V1 packets retained in exterior [0,102) and existing phone POV [572,612) to avoid unnecessary visual changes. Other interior source is rerendered.
- Exact approved cue timing and audio unchanged; root remuxes exact audio and untouched workshop arrival. No new TTS, paid dependency, or publication.

Replay from archive root: Python 3, Pillow, NumPy, SciPy, ffmpeg/libx264. Render python render_hd.py 102 272, then 272 442, then 442 656; use concat_v2.sh with exact V1 picture located in sibling s03-bus/Houma-S03-Bus-Picture-0000-0656.mp4 SHA dbbf0e4ac8a83f7a5b9c60bb2fcf5c32931da487045868263516885ba3dcce72. Entire editable source is also capable of rendering [0,656) directly if exact original packet preservation is not required. No external media beyond existing approved source.
