# Houma EP01 • The Invitation • Director R1c

Private Studio review revision, 2026-12-30. Keep the original scene videos and sources. This is an editable delta built on the current cartoon renderer. No online services are used by the replay.

## Replay in a fresh, private Linux folder

1. Unzip this package. Preserve qa/ as supplied if you want to retain the original evidence separately before replay. Replaying refreshes qa/ in the working copy.
2. Make in/ alongside replay.sh. From inputs.json obtain each of 1.zip to 6.zip and 1.mp4 to 6.mp4 using https://drive.google.com/file/d/ID/view and the listed Drive ID. Save the original bytes with these numbered filenames, including the ZIPs intact. The other three entries are reference only. The script checks all twelve hashes before extraction.
3. Use the Studio environment with Python 3.12, Pillow 13 with RAQM, NumPy 2.3.5, SciPy 1.17, DejaVu Sans and FFmpeg/ffprobe 7.1.6 with libx264. From this directory run `WORKERS=5 bash replay.sh`. This expects the directory out/ to be absent. Reduce WORKERS on smaller hosts. The source ZIPs are trusted private Studio inputs.
4. Review out/Houma-EP01-S01-S06-R1c.mp4, the higher bitrate R1c-HQ.mp4 with the same prefix, and the exact individual files named in qa/delivery.json. Intermediate names such as S03-R1.mp4 are build products. Any differences in rendering environment can affect exact bytes.

## Editable decisions

- recover.py restores the original scene packages locally. The supplied S01 HD source is only a delta. Its approved drawings are retimed in finish.py, with a new tea-mouth exposure and new Foley. The alarm times out. There is no newly animated switch press.
- Use direction.py with movement-notes.md for gaze, preload and step paths. picture.py wraps the native actor, uses the approved corrected D031 for S02, renders selected ranges and handles the S03 boarding insert. acting.py and details.py control the scene performances. pickup.py deals with the foreground carton matte. For S04 inspect frames 1380–1382 inclusive with the sticker visible and both sides of the edit. The first elbow change is still sharp.
- All drawing arguments are original zero-based scene frames at 24 fps. S05 loses [459,577) in picture and sound. This trims the repeated identification and leading affirmation. Subtract 118 frames from later source marks. The remaining secret and invitation use the actual takes. Keep the bitten bread across the S06 transition. Late-day sunlight is a graded mask.
- sound.py works from the approved mixes, exact speaker stems where available and locally made Foley. It adds overlaps across all five joins. It cannot fully isolate effects already mixed in. finish.py muxes one continuous sound stream. delivery.sh creates both viewing files. No new voices.
- check.py verifies PTS, frame counts, audio length and every decoded HQ picture against the revised scenes. The two comparison sheets pair original and revised moments. A clean extraction independently reproduced 13 selected PNGs and all six WAVs byte for byte. The replay script consolidates the commands used for the build. A second full clean render was not performed.

## Delivery

For the archived lossless reassembly of the HQ file, run `cat EP01-S01-S06-Director-R1c-HQ.mp4.part0 EP01-S01-S06-Director-R1c-HQ.mp4.part1 > R1c-HQ.mp4`. Verify SHA-256 5bb77d3d5bbdf64b9ed73b9694c74bc7d27e8bb18356d90df7618bd5d7e129e2. The single viewing MP4 SHA-256 is 42168487cc2dac38b12087605a6f4796b67800626a5a183a9d83b1eecf3704ec. The latter is a picture transcode with the same AAC stream. Both are 1280×720 at 24 fps, 9,640 frames. Independent disposition is GO for owner review only.
