# Optional audio region measurements
No new ASR model, network access, voice regeneration, installation, storage, or publication. This module is opt-in and independent of the existing language bridge and Studio QA. Native listening and artistic approval remain unavailable here.

## API
`analyze_audio(local_path, config, *, ffmpeg='ffmpeg', ffprobe='ffprobe') -> dict`
Use existing QA runner integration `--audio-regions config.json`. Invalid config or prohibited path raises ValueError; no shell, arbitrary URL or extra FFmpeg arguments from config. NumPy is optional; the rest of the pre-existing QA remains usable without it. The module reports unavailable if NumPy is not present.

`audio-regions.example.json` is the exact configuration of the authorized R5 confession rough. Place reference files next to that video in the same local directory, or a contained relative subdirectory. Reference path is relative to the VIDEO DIRECTORY, not the config location. Input video given separately on CLI. Every reference must have exact expected file SHA-256 and expected start seconds relative to container origin. `search_s` default .4, bounded .02–2 seconds. The whole reference + symmetric search must fit the continuous mix. A missing file is a missing reference, not proof of missing audible dialogue. To supply a missing deliberate expected take use its known original hash; never fabricate a hash if no take exists.

```json
{
  "references": [
    {
      "id": "dialogue-1",
      "path": "raw-takes/line1.mp3",
      "sha256": "<actual 64-hex input hash>",
      "start_s": 0.75,
      "search_s": 0.4
    }
  ],
  "mouth_regions": [
    {
      "id": "taher-native-confession",
      "start_s": 160.08333333333334,
      "end_s": 167.04166666666666,
      "width": 1920,
      "height": 1080,
      "fps": "24/1",
      "roi": [888,532,80,30],
      "luma_threshold": 110,
      "max_lag_frames": 12
    }
  ]
}
```
The example ROI is only the original R1 confession, not the R5 rough or another camera. Select a stable native coded ROI per shot with a consistent mouth/shape, no cuts, other character, or occluder in the patch. No auto-cropping or scaling. Camera moves and face turns require a different explicit ROI or a tracked mask not implemented here. Start/end must be frame aligned and match decoded native PTS.

## Supported bounds and provenance
- Local regular media max 600 s (selected scene/short-film analysis, not hour-long VOD ingestion), 2 GiB. Reference max 30 s/64 MiB, max 64 references. Max 16 ROIs of .5–15 s at 10–60 native fps, 65,536 pixels each. Direct media demuxers only (mov/mp4, mp3, wav, matroska, ogg, flac, AAC, AVI) with file/pipe protocol whitelist; no user-provided URL or traversal, reference symlink may not escape source directory. subprocess timeouts; up to two decode/filters threads.
- Source and references SHA-256, original native sample rate/channels/PTS/count reported. Mono float32 16 kHz **analysis-only** copy; source untouched. Native timeline rejects cumulative drift, gaps, overlapping/nonmonotonic PTS and decoded sample-count mismatch; AAC padding represented by decoded native frames within bound. No arbitrary channel/stream-selection; multiple audio/video streams are explicitly unsupported. Very short clips, search extending past start/end, excessive source durations, or indeterminate PTS are unsupported, not assumed good.
- FFT-computed Pearson normalized cross-correlation, threshold .75 plus separation from next peak outside ±20 ms by .06; reject boundary matches. Thresholds are conservative heuristics, not probability or identity confidence. Positive offset means later than expected, in seconds; precision from 16k sample grid plus timestamp rounding, AAC coding/filter/boundary uncertainties.
- `MATCHED` means probable reference waveform present at measured offset; not final decision on timing tolerance. Low/ambiguous/boundary matches have null offset (pitch change, time stretch, heavy overlap, effect, alternate take or absent speech all possible). NCC/runner-up are diagnostics rather than model confidence. `REFERENCE_HASH_MISMATCH` and `MISSING_REFERENCE` concern input provenance. `NO_AUDIO` is a verified missing audio stream, not bad quality (silent animation tests are intentional). `MEASURED` means the media was successfully analyzed and not every reference matched.
- Mouth uses source video frame PTS verified by ffprobe and exact decoded filter `showinfo` absolute PTS with `-copyts`; rejects inconsistent native dimensions/rational fps/count/PTS. Dark luma pixel area within the manually identified mouth region compared with exact audio sample intervals from the native presentation timestamps. No frames forced/inserted. Correlation among small candidate lags is a crude aperture/activity proxy. A gap below 0.03 correlation from the next-best candidate (including adjacent lags) means relative lag uncertain and the lag field is null. Static mouth or silent audio with no variance is undefined. Nonmeaningful correlation/boundary has null lag. A positive lag means audio activity later. Never label the output phonetic lip sync or listening.
- Status identifies method and limitations, not creative approval: `native_audio_perception:false` always. Audio input route is currently blocked; human native-ear assessment and actual continuous playback are still needed for Darija, emotional delivery, intelligibility, mix/audiovisual storytelling, and fine viseme claims.

## Reproduction
Unit suite (all local synthetic test fixtures, no model):
```sh
cd <isolated-audio-module>
OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -v
```
Optional external fixtures not bundled with repository:
```sh
OPENBLAS_NUM_THREADS=1 python validate_actual.py <authorized-artifacts-root> <isolated-output-directory>
```
Requires recovered `bicycle-remake-proof/input/reference` and `studio-av-integration/validation/confession` assets, not public downloads. This script uses existing raw-take SHA register and writes only the evidence/config outputs. R1/R5 results are retained separate from general unit tests. Root independently ran the integrated R5 with both per-shot mouth ROIs (42/96 actual frames). No user-provided audio bytes added to the reusable repository.

## Observed previous pilot results
Before final exact FFmpeg PTS filter guard was added, R1 24/28 waveform matches, max absolute 0.625 ms, NCC .805529–.955371; four historically held pitch-transformed child takes reported UNCERTAIN_LOW_CORRELATION and null offsets (.082535–.153642). 13 historical missing dialogue entries lacked reference hash and were not included in matching; mix presence does not mean speech. Actual 167-frame Taher mouth ROI correlation .873966 at zero frames, -1 near-tie .869725. R5 exact gain-adjusted original raw takes matched zero offset and NCC .999993/.999994; root integrated actual shot ROI correlations .591644 (Taher, −1, −2 near tie .588795) and .554677 (Amin, −1), not precise sync. Those earlier candidate scores are not validated offsets under the conservative near-tie gate. Unit controls recover a known +6-frame audio delay for both reference matching and mouth imagery, reject wrong and repeated ambiguous clips, silence, bad geometry, partial-frame range and audio PTS gap. Test fixtures skip without optional NumPy/FFmpeg.
