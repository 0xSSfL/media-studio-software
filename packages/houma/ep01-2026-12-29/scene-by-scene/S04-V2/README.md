# Houma S04 — workplace Monday V2 localized correction

Scope and approved inputs as V1, exact 2005 native 720p24 frames (83.541667s), global [5106,7111). Prior V1 picture included for exact packet replay (SHA 1e2440374d3cb1b3b9473d1a6610ff5df98b9cfed51e6293b3c25acf105ecb14). Prior first picture candidate was held by two independent reviewers. No owner delivery until exact V2 actual visual review passes.

V2 changes only:
- [0,96) greeting: original exact S03 seam preserved, Amin opens eyes, looks toward Hamza, actual D045 Darija mouth shape and small head nod. Original reply/voice/timing.
- [259,322) second carton: lift from supported cabinet, lower vertically to farther tabletop plane while on right of face, then slide left below mouth. Palm remains assigned to carton; exact original glass restored in foreground to show different depth, no face obstruction.
- [862,1436) sleeve gag: address slip attaches to visible shirt cuff on outside upper arm above parcel rather than overlapping adjacent carton. Right arm raises slightly on reveal, corrected actual hand transfer paths from table to sleeve to correct parcel. One unique slip each.
- [1724,1964) courier: distinct male original-style courier keeps first parcel; natural single continuous head turn toward right-hand exit, eyes lead, same head contour, departure into actual doorway behind restored jamb. No reverse front-facing retreat, no added dialogue. Existing second carton queued at pickup edge and bag on chair stay intact.

Unchanged V1 original packet ranges [96,259), [322,862), [1436,1724), [1964,2005); independently verified exact packet data and native decoded frame hashes. Original narration/approved D045–D063 audio remains unchanged and separately muxed by root. No spending/TTS/whole episode assembly/publication.

Replay: Python/Pillow/NumPy/SciPy/FFmpeg. Render python render_hd.py for [0,96), [259,322), [862,1140), [1140,1436), [1724,1964). Then concat_s04_v2.sh and verify_s04_v2.py. Baseline original picture and receipt are bundled for exact copy. Full source can render all 2005f directly if bit-exact old packet preservation not required. Actual decoded samples, manifest and clean-room replay evidence retained.
