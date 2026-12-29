# Houma S03 — bus picture segment, native HD

Exact approved scene timeline, first 656 frames of 728: bus stop, ride, D039–D044. Remaining [656,728) workshop arrival belongs to separate producer and is intentionally out of scope. No audio changes; the producer remuxes exact original approved cue mix.

Recovery: original DAY Editable Parts 01/02, Street/Bus editable source, approved S02 native HD implementation, and approved Studio day-shoes / bag state. Source is independent of S02 output and self-contained for the first 656 frames.

Changes:
- Native source stage 2560x1440, actual actor/phone/parcel/route/mask calculations performed before 1280x720 final scaling; no final-video upscaling.
- Stationary next bus marked route 18, Amin approaches the open doorway along real depth and cuts at arrival, without passing through the exterior wall.
- Foreground parcel passenger is unrelated to Si Hassan: original cartoon body architecture, burgundy cap, clean-shaven face, blue-green garment. Seated hips sit on grounded cushion, short bent legs visibly dangle beneath its rail; parcel held by two hands and supported at lap. Amin's assistance is temporary stabilization; parcel stays with this passenger.
- Removed original painted rear humans using existing masks; background cartoon extras have different costume colors and face away/look towards the aisle rather than camera.
- Keep approved Amin cap, bag strap, tan shoes, planted feet and rail hand grip; phone stays in hand during help. A close POV reminder is physically held, shows legible 08:48 / دوز عند سي الطاهر, no duplicated Amin in background.
- Original action timings and dry cue samples intact. No new voice, paid models, asset generation, or publish action.

Replay: Python 3, Pillow, NumPy, SciPy, ffmpeg/libx264. From archive root run `mkdir -p output-render`; `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python render_hd.py 0 220`, then 220 438, then 438 534, then 534 656. Join H264 video segments via ffmpeg concat demuxer stream copy. Do not extend source beyond f655; other producer owns workshop.
