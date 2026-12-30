#!/usr/bin/env python3
"""JarlSpunk regression: V2 light export must fail, corrected must pass.

Plus ffprobe-verified gate + packaging caller: degraded media is REJECTED
through package_clip.py (no package written) even when the caller declares
1080p intent, and an eligible 1080p render PASSES through the same path.
Media fixtures are generated in-test with ffmpeg lavfi; the media tests are
skipped cleanly when ffmpeg/ffprobe are absent.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC_DIR))
from quality_gate import check, evaluate_files, probe_media
from clipmint_components import validate_loudness

SRC = {"height": 1080, "fps": 30, "crop_width": 1334}
HAVE_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def _have_libx264():
    # 2026-12-25 review: on a host whose ffmpeg lacks libx264 the media
    # fixture class ERRORed instead of skipping. Preflight the encoder.
    if not HAVE_FFMPEG:
        return False
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"],
                          capture_output=True, text=True, timeout=60)
    return " libx264 " in proc.stdout


HAVE_LIBX264 = _have_libx264()


class TestQualityGate(unittest.TestCase):
    def test_v2_light_fails(self):
        out = {"width": 640, "height": 360, "fps": 30, "bitrate": 93626}
        self.assertGreaterEqual(len(check(SRC, out)), 2)

    def test_corrected_passes(self):
        out = {"width": 1920, "height": 1080, "fps": 30, "bitrate": 3311425}
        self.assertEqual(check(SRC, out), [])

    def test_fps_drop_fails(self):
        out = {"width": 1920, "height": 1080, "fps": 30, "bitrate": 3311425}
        self.assertTrue(check({"height": 1080, "fps": 60, "crop_width": 1920}, out))


class TestRoleAndAudioPolicy(unittest.TestCase):
    """2026-12-25 independent review: master/review were identical,
    1080p30 -> 720p60 passed both, and audio was not in the decision."""

    SRC1080 = {"width": 1920, "height": 1080, "fps": 30, "has_audio": True}

    def test_master_downscale_fails_review_passes(self):
        out = {"width": 1280, "height": 720, "fps": 30,
               "bitrate": 9000000, "has_audio": True}
        self.assertTrue(any("master" in i
                            for i in check(self.SRC1080, out, review=False)))
        self.assertEqual(check(self.SRC1080, out, review=True), [])

    def test_fps_inflation_fails_both_roles(self):
        out = {"width": 1920, "height": 1080, "fps": 60,
               "bitrate": 9000000, "has_audio": True}
        for review in (False, True):
            self.assertTrue(any("inflated" in i for i in
                                 check(self.SRC1080, out, review=review)))
        self.assertEqual(check(self.SRC1080, out, allow_fps_increase=True), [])

    def test_review_probe_case_no_longer_passes_as_master(self):
        out = {"width": 1280, "height": 720, "fps": 60,
               "bitrate": 9000000, "has_audio": True}
        self.assertGreaterEqual(len(check(self.SRC1080, out)), 2)

    def test_missing_audio_fails_unless_declared_silent(self):
        out = {"width": 1920, "height": 1080, "fps": 30,
               "bitrate": 9000000, "has_audio": False}
        self.assertTrue(any("audio" in i for i in check(self.SRC1080, out)))
        self.assertEqual(check(self.SRC1080, out, allow_silent=True), [])

    def test_undeclared_aspect_change_fails_declared_reframe_passes(self):
        out = {"width": 720, "height": 1280, "fps": 30,
               "bitrate": 9000000, "has_audio": True}
        self.assertTrue(any("aspect" in i for i in
                             check(self.SRC1080, out, review=True)))
        self.assertEqual(check(self.SRC1080, out, review=True,
                               allow_reframe=True), [])
        cropped = dict(self.SRC1080, crop_width=607)
        self.assertFalse(any("aspect" in i for i in
                              check(cropped, out, review=True)))

    def test_missing_bitrate_fails_instead_of_crashing(self):
        out = {"width": 1920, "height": 1080, "fps": 30, "has_audio": True}
        self.assertTrue(check(self.SRC1080, out))

    def test_true_peak_and_loudness_policy(self):
        # Review-measured deliveries: -13.98 LUFS / +0.18 dBTP and
        # -17.10 LUFS / +1.21 dBTP must not validate against -16/-1.5.
        self.assertFalse(validate_loudness(
            {"integrated_lufs": -13.98, "true_peak_db": 0.18})["pass"])
        self.assertFalse(validate_loudness(
            {"integrated_lufs": -16.0, "true_peak_db": 1.21})["pass"])
        self.assertTrue(validate_loudness(
            {"integrated_lufs": -16.2, "true_peak_db": -1.8})["pass"])


class TestAcquisition(unittest.TestCase):
    def test_acquired_below_native_fails(self):
        src = {"height": 480, "native_height": 1080, "fps": 30, "crop_width": 854}
        out = {"width": 854, "height": 480, "fps": 30, "bitrate": 1500000}
        self.assertTrue(check(src, out))

    def test_no_crop_width_ok(self):
        src = {"height": 1080, "fps": 30}
        out = {"width": 1920, "height": 1080, "fps": 30, "bitrate": 3311425}
        self.assertEqual(check(src, out), [])


def _render(path, size, rate, crf=None, bitrate=None, audio=False,
            volume_db=5.7):
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "lavfi", "-i", f"testsrc2=size={size}:rate={rate}:duration=2"]
    if audio:
        # Bare lavfi sine measures ~-21.7 LUFS; +5.7 dB lands ~-16 LUFS,
        # inside the gate's -16 +/- 1 policy with true peak ~-12 dBTP.
        cmd += ["-f", "lavfi", "-i", "sine=frequency=440:duration=2",
                "-filter_complex", f"[1:a]volume={volume_db}dB[a]",
                "-map", "0:v", "-map", "[a]"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p"]
    if crf is not None:
        cmd += ["-crf", str(crf)]
    if bitrate is not None:
        cmd += ["-b:v", bitrate, "-maxrate", bitrate, "-bufsize", bitrate]
    if audio:
        cmd += ["-c:a", "aac", "-shortest"]
    cmd.append(str(path))
    subprocess.run(cmd, check=True, capture_output=True, timeout=300)


@unittest.skipUnless(HAVE_FFMPEG and HAVE_LIBX264,
                     "ffmpeg/ffprobe/libx264 not available (encoder preflight)")
class TestProbedGateAndPackaging(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        cls.source1080 = d / "source1080.mp4"
        cls.eligible = d / "eligible1080.mp4"
        cls.degraded = d / "degraded360.mp4"
        cls.source60 = d / "source720_60.mp4"
        cls.output30 = d / "output720_30.mp4"
        cls.source480 = d / "source480.mp4"
        _render(cls.source1080, "1920x1080", 30, crf=18, audio=True)
        _render(cls.eligible, "1920x1080", 30, crf=18, audio=True)
        _render(cls.degraded, "640x360", 30, bitrate="100k")
        _render(cls.source60, "1280x720", 60, crf=18)
        _render(cls.output30, "1280x720", 30, crf=18)
        _render(cls.source480, "854x480", 30, crf=18)
        cls.silent1080 = d / "silent1080.mp4"
        cls.loud1080 = d / "loud1080.mp4"
        cls.review720 = d / "review720.mp4"
        cls.portrait = d / "portrait720x1280.mp4"
        _render(cls.silent1080, "1920x1080", 30, crf=18)
        _render(cls.loud1080, "1920x1080", 30, crf=18, audio=True,
                volume_db=20)
        _render(cls.review720, "1280x720", 30, crf=18, audio=True)
        _render(cls.portrait, "720x1280", 30, crf=18, audio=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _package(self, source, output, dest, *extra):
        return subprocess.run(
            [sys.executable, str(SRC_DIR / "package_clip.py"),
             "--source", str(source), "--output", str(output),
             "--dest", str(dest), *extra],
            capture_output=True, text=True, timeout=300)

    def test_probe_measures_actual_media(self):
        m = probe_media(self.eligible)
        self.assertEqual((m["width"], m["height"]), (1920, 1080))
        self.assertEqual(m["codec"], "h264")
        self.assertAlmostEqual(m["fps"], 30.0, delta=0.1)
        self.assertAlmostEqual(m["duration"], 2.0, delta=0.2)
        self.assertGreater(m["bitrate"], 2_500_000)

    def test_degraded_rejected_through_packaging(self):
        dest = Path(self.tmp.name) / "pkg-degraded"
        # Caller declares 1080p native intent; measured media still fails.
        proc = self._package(self.source1080, self.degraded, dest,
                             "--native-height", "1080")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertFalse(dest.exists(), "FAIL must write no package")

    def test_eligible_1080p_passes_through_packaging(self):
        dest = Path(self.tmp.name) / "pkg-eligible"
        proc = self._package(self.source1080, self.eligible, dest,
                             "--native-height", "1080",
                             "--expected-duration", "2")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue((dest / self.eligible.name).is_file())
        evidence = json.loads((dest / "quality-gate.json").read_text())
        self.assertTrue(evidence["gate"]["pass"])
        self.assertEqual(evidence["gate"]["output"]["height"], 1080)

    def test_fps_drop_rejected_via_probe(self):
        result = evaluate_files(self.source60, self.output30)
        self.assertFalse(result["pass"])
        self.assertTrue(any("fps" in i for i in result["issues"]))

    def test_acquired_below_native_rejected_via_probe(self):
        result = evaluate_files(self.source480, self.eligible,
                                native_height=1080)
        self.assertFalse(result["pass"])
        self.assertTrue(any("below native ceiling" in i
                            for i in result["issues"]))

    def test_probe_reports_audio_stream(self):
        m = probe_media(self.eligible)
        self.assertTrue(m["has_audio"])
        self.assertEqual(m["audio"]["codec"], "aac")
        self.assertGreater(m["audio"]["sample_rate"], 0)
        self.assertFalse(probe_media(self.silent1080)["has_audio"])

    def test_voiced_source_silent_output_blocked_in_packaging(self):
        dest = Path(self.tmp.name) / "pkg-silent"
        proc = self._package(self.source1080, self.silent1080, dest,
                             "--native-height", "1080")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("audio", proc.stdout)
        self.assertFalse(dest.exists(), "FAIL must write no package")
        # The same file packages when silence is explicitly declared.
        dest2 = Path(self.tmp.name) / "pkg-silent-declared"
        proc = self._package(self.source1080, self.silent1080, dest2,
                             "--native-height", "1080", "--allow-silent")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        evidence = json.loads((dest2 / "quality-gate.json").read_text())
        self.assertTrue(evidence["gate"]["intent"]["allow_silent"])

    def test_loud_output_rejected_on_measured_loudness(self):
        result = evaluate_files(self.source1080, self.loud1080)
        self.assertFalse(result["pass"])
        self.assertTrue(any("loudness" in i for i in result["issues"]),
                        result["issues"])
        self.assertIsNotNone(result["audio_measurement"]["true_peak_db"])

    def test_eligible_measurement_recorded(self):
        result = evaluate_files(self.source1080, self.eligible,
                                native_height=1080)
        self.assertTrue(result["pass"], result["issues"])
        self.assertTrue(result["decode_ok"])
        self.assertAlmostEqual(
            result["audio_measurement"]["integrated_lufs"], -16, delta=1.0)
        self.assertLessEqual(
            result["audio_measurement"]["true_peak_db"], -1.5)

    def test_master_downscale_rejected_review_accepted(self):
        master = evaluate_files(self.source1080, self.review720,
                                role="master")
        self.assertFalse(master["pass"])
        self.assertTrue(any("master" in i for i in master["issues"]))
        review = evaluate_files(self.source1080, self.review720,
                                role="review")
        self.assertTrue(review["pass"], review["issues"])

    def test_fake_doubled_fps_rejected(self):
        # output30 is 720p30, source60 the same picture at 60fps.
        result = evaluate_files(self.output30, self.source60,
                                role="review", allow_silent=True)
        self.assertFalse(result["pass"])
        self.assertTrue(any("inflated" in i for i in result["issues"]),
                        result["issues"])

    def test_undeclared_portrait_stretch_rejected_reframe_accepted(self):
        stretched = evaluate_files(self.source1080, self.portrait,
                                   role="review")
        self.assertFalse(stretched["pass"])
        self.assertTrue(any("aspect" in i for i in stretched["issues"]))
        reframed = evaluate_files(self.source1080, self.portrait,
                                  role="review", allow_reframe=True)
        self.assertTrue(reframed["pass"], reframed["issues"])

    def test_missing_media_rejected(self):
        result = evaluate_files(self.source1080,
                                Path(self.tmp.name) / "nope.mp4")
        self.assertFalse(result["pass"])


if __name__ == "__main__":
    unittest.main()
