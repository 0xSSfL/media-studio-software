# The Invitation · EP01 | Private picture revision
The synchronized comparison uses the actual preceding 720p master on the left and the revised master on the right. Its header marks the start of each excerpt in seconds. The comparison soundtrack is cut from the existing mix and encoded for the reel. The complete master and the review retain the input AAC stream intact.

## What to inspect
* 00:10.50–13.46. Amin leans over before the handset leaves the bedside table. Follow the edge under his thumb into the 08:15 check.
* 00:19–25.08. He starts with the wrong shoe in sleepwear, spots the folded tee, grasps its edge and spreads the fabric. The large round head requires an exaggerated elastic collar. This is a drawn performance. Sleeve entry and the final hem settling are stylized.
* 00:29.67–38.00. Shoes stay on the floor, then each heel lands. The keys sit beside the right shoe. Follow his right hand to the ring, bag opening and handle. The carry moves from hand to shoulder across the home-to-street cut.
* 01:02.25–01:05.67 and 01:18–01:24.33. Tea grip, breakfast bag, rise and a short cap toss at the chair. I kept the revised episode’s late cap beat. The screenplay’s bedroom mirror business is not depicted. The exaggerated toss has a short unheld interval before the hat settles.
* 01:35–03:32.75. Same bag on the commute. Two-shot for gestures, finite background passes, Taher approaches the bike clear of the wheel, bus passenger stays on the bench before sharing a parcel. The missed bus remains a curb stop. No run into traffic.
* After 03:32.75 all 14,150 master picture packets are copied intact. Later work and evening scenes were sampled, not reanimated. The original limited turns, held reactions and envelope-driven mouths remain visible. Check gait and the chair-to-hall cut at speed. Pose coordinates do not guarantee clean silhouettes or good acting.

## Editable delta
Use the original private production tree. Extract into a **new sibling** next to scene01, day-qa, day-scenes, evening-scenes and CORRECTED. The earlier master restoration manifest, source links and exact dependency hashes are included. This delta requires the original art, rig, cue maps and audio. Use the restored environment with Python 3, Pillow, NumPy, SciPy, FFmpeg, FFprobe, DejaVu fonts and Bash. No installation, TTS or external service is used by the rendering code.

Run `sha256sum -c SHA256SUMS` after extraction. Run `bash reproduce.sh check` for the native selected frames. Run `bash reproduce.sh` for the complete conform. The script writes only in the new working copy. Keep each render in a fresh directory. build.py applies other.py and inserts costume.py, dressing.py and table.py into the included prior scene01-v2.py template. daybuild.py applies the commute edit to the existing day-qa source. Change those inputs before rebuilding. morning.py and day/source are the compiled working scripts for inspection.

The master uses 12 unique drawings per second exposed twice for the 95-second morning, then 24 fps for the street and bus. Frame 5106 resumes the prior master on a keyframe. Verify with verify.py. locks.json records all 163 input cues. The benchmark compares only expression lighting cache on/off, on identical revised frames with identical output dimensions and drawing settings. Run python benchmark.py to repeat in isolated processes. Each raw RGB hash must match. This is not an end-to-end speedup estimate.

All material is private. The artistic decision belongs to Souhaib.
