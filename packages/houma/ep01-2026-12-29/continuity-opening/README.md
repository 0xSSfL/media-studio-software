# Houma • The Invitation | Private review cut

The 3:32.75 candidate starts at episode frame zero. It covers D001–044 with the original AAC mix. No change was made to the rest of the episode. The street comparison starts at episode frame 2888 and its listening track is re-encoded. Use the combined cut for sound review.

* 00:06–00:20. Blanket sweep, leg swing, feet down, forward load, steps and phone.
* 00:20–00:24. The shirt stays on the chair until frame 504. Follow the near cuff to the other hand and the gathered opening as the chin pops through. The cartoon sleeve threading is abbreviated.
* 02:00.33–03:02.42. Follow Taher's elbow past the saddle, the held grip and his eyes as Amin asks about the wheel. Watch the street behind the two-shot and the shopkeeper's warning.
* 03:06.67–03:29.75. Street fronts and posts pass behind the coach window frames. The original road scenery is a painted panorama. Distant painted riders remain part of the bus interior.

## Work from a fresh extraction

Keep all extracted directories together. The sibling named astra-revision is a minimal runtime subset local to this package. Never extract over a live project. Verify with `sha256sum -c SHA256SUMS` from the extraction root. Run `bash continuity-opening/reproduce.sh check` for actual selected frames. It needs the existing Python 3 / Pillow / NumPy / SciPy production environment with DejaVu fonts. No network service is used.

For the entire scoped cut place the [exact earlier opening MP4](https://drive.google.com/file/d/1muIJUuMt-EGUon-A9lNBq2LM_o1r7Q9N/view) at continuity-opening/input.mp4. Its SHA is checked by reproduce.sh. Run `bash continuity-opening/reproduce.sh all` on a clean copy with FFmpeg and FFprobe. The original input supplies the unchanged sections and final mix. Never substitute a proxy with different keyframes. The prior editable revision is [here](https://drive.google.com/file/d/1yeSJ3vdgU1wEVBtetb5EcFDn4lw9P_BP/view).

Edit wake.py, pull.py and baseline.py for the opening. Edit lane.py, ride.py and daybuild.py for the street and coach. The assembled morning.py, s02.py, s03.py and character_faces.py are regenerated. Original output receipts are under evidence. All coordinates are in the 1280×720 scene. Opening drawing n is shown on frames 2n and 2n+1. Add 2280 to local street frames and 4378 to local coach frames. The distance checks are palm and foot estimates in image coordinates, not collision tests. The 163-cue lock file is inherited. Only the first 44 cues occur in this cut.

## Full episode conform (private)
The separate reviewer accepted the corrected bedroom, bicycle and bus sequence for owner review. Root conformed the 5106 picture packets and preserved the 14150 original tail packets and full original AAC/PCM. [Full review film](https://drive.google.com/file/d/1hKl-HvRbNBBOPapRmhYlvZZjvIIxVOfR/view) · [exact master restore manifest](https://drive.google.com/file/d/13VRVD79nyKn6DdNnVVz0qkSNQMJNejqZ/view) · [complete editable source archive, evidence and media](https://drive.google.com/file/d/1m6_QmHiQ4gbCuOggIJDOJO-WiGopCxMT/view). conform-full.sh runs in the original restored production tree (integrated subdirectory). Git snapshot is code only. No final publication approval.
