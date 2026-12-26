# Optional regional temporal diagnostics

`temporal_regions.py` is a small local-only analysis module for the existing media-intelligence QA workflow. It adds **candidate evidence intervals**, not artistic scores, auto-fixes, pose estimation, sound listening or a new media harness. Legacy review remains unchanged when the option is not used. Existing Studio technical, full-picture, continuous playback (when available) and independent artistic/audio QA all remain required.

## API

```python
from temporal_regions import analyze_video
import json
config = json.load(open("temporal-regions.example.json"))
report = analyze_video("/authorized/local/clip.mp4", config)
if report["status"] != "complete":
    raise RuntimeError(report["error"])
```

The caller may pass explicit local `ffmpeg=` / `ffprobe=` binary names (never shell strings). This module returns a JSON-serializable dictionary. On invalid config, no NumPy, inaccessible media, invalid presentation timestamps/dimensions, too-short/over-budget windows, decoder errors, truncated or extra frames/bytes, unmatched declared stream frame count where available, file modification during analysis or no comparable adjacent pairs, it returns **status=error, regions=[]** and an explanation; it never presents partial results as complete. Only a successfully analyzed clip yields status=complete. This status denotes **diagnostic coverage**, not approval of film quality.

It uses the optional NumPy dependency already pinned by Studio, standard library, local FFmpeg/ffprobe. No SciPy, downloads, external model, network call, paid provider or persistent write. `ffprobe` and `ffmpeg` are restricted to the first video stream using local file/pipe protocols and a forced demuxer matching known video container extensions (.mp4/.mov/.m4v/.mkv/.webm/.avi). No playlist or URL. For actual PTS, ffprobe independently enumerates presentation frames; FFmpeg decodes raw RGB in display order with no FPS conversion, count and geometry are checked. If nonzero video rotation metadata exists the input must be normalized explicitly before the region analysis (avoid silently rotating ROIs). The frame metadata list is bounded; decoder retains one complete RGB frame and previous/current cropped-region state, not the complete film. Evidence comes from decoded pixels, not pose-source guesses.

## Config schema 1

See `temporal-regions.example.json` for a real R3-style region. All rectangles are **native encoded pixel** `[x,y,width,height]`, top-left origin, right/bottom excluded. Frame indices are zero-based; windows are half-open. Unknown fields are errors.

```json
{
  "schema_version": 1,
  "cuts_seconds": [0.0, 3.5],
  "regions": [
    {
      "id": "rider-leg",
      "roi": [800, 630, 350, 250],
      "time_range": [0.0, 6.5],
      "downsample": 2,
      "block_size": 16,
      "search_radius": 8
    },
    {
      "id": "amin-eye",
      "roi": [700, 550, 230, 70],
      "frame_range": [0, 144],
      "downsample": 2,
      "block_size": 16,
      "search_radius": 8,
      "area": {
        "rgb_min": [226, 221, 187],
        "max_red_minus_blue": 54,
        "min_component_area": 40,
        "min_separation_x": 30,
        "max_separation_y": 22
      },
      "expected_events": [
        {"frame_range": [12, 13], "label": "intentional blink reopening"}
      ]
    }
  ]
}
```

The two example regions above illustrate schema fields, **not ROIs for the same shot**. In actual use choose the appropriate region, validate on that shot's native framing and **declare real editorial cuts only** (not detector guessed cuts). `cuts_seconds` sorted, unique presentation-time boundaries within clip. A boundary satisfying previous PTS < cut ≤ current PTS resets pair comparisons for each affected region, including feature events. If no cut within a single continuous shot, leave cuts empty. A wrong or absent cut annotation is not automatically recovered by this opt-in module; use established scene extraction/SMI evidence to propose, then review cut timing. **Time-origin warning:** temporal `time_range`, `cuts_seconds`, and expected-event time ranges are absolute source-video presentation timestamps (PTS), **not** seconds relative to media start. Audio diagnostics may instead use relative media origin. When joining evidence or passing a relative edit-cut list into this module, map both modalities into a documented common timeline (e.g., add the actual first video PTS to video-relative cuts, and account for independently probed audio start time). Do not equate raw video PTS directly with audio-relative seconds or blindly assume first PTS=0. `time_range` uses actual reported presentation timestamps, not assumed fps; the end can cover the actual final frame duration if verified. Use *either* `frame_range` or `time_range`; omit both for full clip within analysis bound. Frame windows that exceed observed coverage fail closed.

- `downsample` defaults 2, range 1–8; region width/height must divide by that factor. Native area features use actual pixels, irrespective of downsample. Motion metrics operate on area-averaged reduced RGB. 
- `block_size` 4–32 (default 16 reduced px); `search_radius` 1–16 (default 8 reduced px). Only ROI block starts and actual pixels from a small surrounding search halo are evaluated. At image edges where full search halo isn't available, edge patches are skipped, never padded or invented. Motion reported as native px, residual is luma error (not physical distance). Patches need standard deviation ≥5 and same-position average luma change ≥2 to measure; no eligible patches => null residual/displacement and `insufficient_changed_texture`, never a fabricated zero measurement.
- `area` is optional and palette-/camera-specific. It tests inclusive RGB minima, inclusive R−B maximum and 4-connected components with at least `min_component_area` native px. A pair requires x-separation > minimum and absolute y difference ≤ maximum; largest right-side paired component area becomes a *presumed far-feature* signal. This is deliberately a simple targeted tool, not general eye/face detection. It does not track or identify human subjects, recognize expressions, or infer ethnicity. Thresholds above were calibrated on actual R11 illustrated eye colors, not valid in other lighting/characters; register a new ROI or use exact known projected artwork masks for future generalized source checks.
- `expected_events` optional list, each label and **one** half-open frame/time window; expected labels annotate the *entering* frame of a candidate transition. No automatic suppression, no change in rank or "pass" on labels: intended blink vs unintended contour pop is reviewer judgment.

## Output and interpretation

`coverage` includes source SHA-256 (top-level), actual byte size, declared frame count where container supplies it, probed/decoded counts, native dimensions, first/last PTS, verified end if available, matching status and explicit PTS source. Frame metadata and RGB order are paired by first selected stream and matching counts (raw stream alone does not carry timestamps); compare the original file/hash and exact timestamps if investigating a decoder anomaly.

Each region returns native rectangle, window, settings, frames in window, cut skips, all comparable transition rows, optional feature areas/events and ranked top candidate transitions. Each row gives preceding/current PTS and frame index, max-channel absolute differences, changed fraction >20/>50, considered and edge-skipped patches, eligible matches, search boundary hits, max/P90 displacement, max/P90 best-match residual and expected labels. Region rankings are deterministic descending score with ties sharing rank, at most eight per metric. Rank denominator excludes null/unmeasurable entries; median only measured rows. These timestamps and ROIs are the evidence contract for the existing review export/index; this module intentionally does not duplicate clip/PNG/contact-sheet generation or upload. Existing renderer owns those artifacts.

What signals may mean (hypotheses to inspect):
- high shift + low residual: a local patch moved coherently;
- high residual + near-zero shift: new/occluded/deformed material may have replaced it;
- both high: motion, camera, texture, contrast or appearance change;
- null shift/residual: insufficient changed texture, not proven absence of movement;
- feature presence changes: possible contour discontinuity, intended blink or change in lighting;
- all metrics low: possibly a thoughtful hold or static puppet; no artistic conclusion.

Bounded work: maximum 16 ROIs, each ≤1,048,576 native pixels, area detector ≤65,536 native pixels, at most 256 substantial components per area frame (too many indicates unsuitable/unbounded pairing; narrow ROI), decoded video ≤16,777,216 pixels/frame and ≤100,000 presentation frames; each region ≤4,096 frames and combined theoretical block search ≤32,000,000 luma comparisons per pair. Review shorter targeted regions/segments if limits reached. Runtime depends on changed texture and clip decode; metadata startup times are not animation production times. FFmpeg and ffprobe configured with two decoding threads each; sequential phases. Metadata probe has a 45-second subprocess timeout; streamed frame probe and RGB decode each have a fixed 180-second monotonic wall deadline covering blocking reads and process wait. The local subprocess is stopped/reaped and the result fails closed on timeout; choose shorter segments if budget is insufficient. The private watchdog limits are not untrusted config fields. No persistent temporary output. Large or mixed-resolution/rotated videos need explicit normalization outside this module. If the stream supplies no container declared count, coverage is conditional on independent ffprobe sequence, decoder completion and matching count, not proof that an externally promised longer movie was never truncated before receipt.

## Verified local examples (not generic thresholds)

Exact R3 native 6.5s / 156@24fps, all frames matched. ROI [800,630,350,250], downsample 2, block16/search8. The known f73→74 (3.083333s) knee swap is highest P90 residual among 112 measurable of 155 adjacent pairs (12.9961 vs measured median 5.3847), with maximum estimated displacement **0.0px**, a strong disocclusion cue. Known layer change f65→66 is rank #2 max shift (18.868px) but this is not its actual 3D limb travel. Other normal projected overlap/leg fold spans rank high as well; do not label every candidate as defect.

Exact R11 native 6s / 144@24fps, all matched. Its already-known one-frame far-eye pops were detected at 17 (177→0 area pixels), 46 (0→156), 67 (197→0), 112 (0→121). f12 (0→102) is actual deliberate blink reopen and is preserved as an alert **annotated** expected; prior actual adjacent-frame check confirms it was not a defect. This is targeted calibration, not blinded detection, no claim of general 100% recall or precise semantic classification.

Independent source/actual visual review still required. These numerical results do not prove natural full-body movement, correct shadows/reflections, story, character identity, facial emotions, natural Darija, speech intelligibility, dialogue acting, mixing or quality score.

## Testing

Run existing package suite (FFmpeg/ffprobe and NumPy available):

```sh
python -m unittest discover -s tests -v
```

Tests create small **lossless synthetic clips** with real native movement, disappearance and VFR timestamps. Fake decoder/probe cases simulate truncated or extra rawvideo, missing/invalid timestamps and inconsistent dimensions without touching actual assets. Additional tests ensure cuts reset, expected blink remains annotated, invalid/ambiguous/out-of-bounds inputs fail closed, local URLs rejected and overly dense feature masks fail. Three stalled local-process tests use a short private deadline to verify ffprobe readline, FFmpeg raw read and decoder wait-after-EOF timeout paths; each child PID is checked reaped. Actual R3/R11 separate reports and exact verification script are with isolated integration evidence. No model weights, audio generation, new toolchain or upstream changes.
