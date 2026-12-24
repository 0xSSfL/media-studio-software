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

SRC = {"height": 1080, "fps": 30, "crop_width": 1334}
HAVE_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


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


class TestAcquisition(unittest.TestCase):
    def test_acquired_below_native_fails(self):
        src = {"height": 480, "native_height": 1080, "fps": 30, "crop_width": 854}
        out = {"width": 854, "height": 480, "fps": 30, "bitrate": 1500000}
        self.assertTrue(check(src, out))

    def test_no_crop_width_ok(self):
        src = {"height": 1080, "fps": 30}
        out = {"width": 1920, "height": 1080, "fps": 30, "bitrate": 3311425}
        self.assertEqual(check(src, out), [])


def _render(path, size, rate, crf=None, bitrate=None, audio=False):
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "lavfi", "-i", f"testsrc2=size={size}:rate={rate}:duration=2"]
    if audio:
        cmd += ["-f", "lavfi", "-i", "sine=frequency=440:duration=2"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p"]
    if crf is not None:
        cmd += ["-crf", str(crf)]
    if bitrate is not None:
        cmd += ["-b:v", bitrate, "-maxrate", bitrate, "-bufsize", bitrate]
    if audio:
        cmd += ["-c:a", "aac", "-shortest"]
    cmd.append(str(path))
    subprocess.run(cmd, check=True, capture_output=True, timeout=300)


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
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

    def test_missing_media_rejected(self):
        result = evaluate_files(self.source1080,
                                Path(self.tmp.name) / "nope.mp4")
        self.assertFalse(result["pass"])


if __name__ == "__main__":
    unittest.main()
