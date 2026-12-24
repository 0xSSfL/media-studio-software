#!/usr/bin/env python3
"""JarlSpunk regression: V2 light export must fail, corrected must pass."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from quality_gate import check

SRC = {"height": 1080, "fps": 30, "crop_width": 1334}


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


if __name__ == "__main__":
    unittest.main()

class TestAcquisition(unittest.TestCase):
    def test_acquired_below_native_fails(self):
        src={"height":480,"native_height":1080,"fps":30,"crop_width":854}
        out={"width":854,"height":480,"fps":30,"bitrate":1500000}
        self.assertTrue(check(src,out))
    def test_no_crop_width_ok(self):
        src={"height":1080,"fps":30}
        out={"width":1920,"height":1080,"fps":30,"bitrate":3311425}
        self.assertEqual(check(src,out),[])
