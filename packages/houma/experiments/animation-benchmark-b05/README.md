# B05 original animation benchmark (experimental, internal only)

A 15-second original story, produced with the approved Studio cast and Tangier courtyard plate. Five iterative outputs; independent Main review on B03 identified opening scale, rushed gait/prop weight, and hold/beat-density gaps. B05 addresses these. This is a technique proof, NOT artistic parity, owner approval, or an authorization to scale/publicly release.

## Restore
Use the existing private D36 native editable source archive (Drive ID `1Y7788RiAtDs4zjFYz134t3EezMHmFiXc`, SHA256 `1e0b6446be1d0f7ccaaf33e40388f7374cddd306eafabd1695f8a2a29284d1ad`). Extract it in an isolated writable project and identify the folder containing `native_layered.py` and `project/sky-proof/`. Set `STUDIO_NATIVE_ROOT` to that absolute path. Do not modify the archived D36 files or Film 1.

Requirements: the existing Studio Python environment (Pillow, NumPy, SciPy) and FFmpeg. No models/downloads/network spend. Run in a new dedicated output directory. This module deliberately patches the existing art callback only inside its standalone render process; do not import it into a long-lived production renderer or treat it as a general replacement. Keeps the original rig joint positions. Code-only, no third-party reference video/audio/assets in this package.

```sh
export STUDIO_NATIVE_ROOT=/absolute/path/to/extracted/v71-d36-native
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python verify_benchmark.py
OPENBLAS_NUM_THREADS=1 python sound.py
ffmpeg -i original-foley.wav -af 'loudnorm=I=-19:TP=-1.5:LRA=7' -ar 48000 original-foley-B05-mix.wav
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python sequence.py --start 0 --end 360 --out frames
ffmpeg -framerate 24 -i frames/%04d.jpg -i original-foley-B05-mix.wav -map 0:v -map 1:a -c:v libx264 -preset fast -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -t 15 benchmark.mp4
ffmpeg -v error -xerror -i benchmark.mp4 -f null -
```

Receipts: 5/5 specific tests PASS; 27 sampled grip goals max residual 0.0 logical pixels, 72 stance goals max 3.282/p95 1.124 logical pixels; 360 authored frames, 1920×1080 at 24fps and 15s. B05 original SHA `f03750e3436b8024f1fa09aafa3e445684a5096190e8e8b382a3281672eb2d59`; Drive ID `19XZcwlUS7OJEmf5Qxmb7WhhDgOcQY4dC`. Render 43s on existing CPU with four frame-range workers. Exact encoded output may depend on library/codec versions. No claim Windows/GPU portability validation, native-audio audition, audience validation, or quality parity. Existing project and tests unchanged.

## Reuse
Use the broad tapered sleeve/hand art only as experimental skin; its value is retaining bone pivots and palm anchors. Direction wins over raw complexity: direct a readable opening medium shot, cut wide for geography, create a contact insert, stagger reaction and eyeline change, end on the payoff. Stage the path length/step count from duration, measure support and palm-target residuals, restamp a real grasp after compositing shared prop, add a timed practical contact shadow. No copied reference characters or content; never embed reference soundtrack. Review actual video and perform owner eye/ear gate before applying to the next story.
