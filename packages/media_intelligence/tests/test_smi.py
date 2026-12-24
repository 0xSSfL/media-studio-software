#!/usr/bin/env python3
"""Unittest suite for smi.py. Generates its own media (ffmpeg lavfi);
video test skips gracefully when ffmpeg/ffprobe are absent."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SMI = Path(__file__).resolve().parent.parent / "smi.py"
HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def smi(*a):
    r = subprocess.run([sys.executable, str(SMI), *a],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


class TestCatalogue(unittest.TestCase):
    def test_median_x_median_views_per_day(self):
        with tempfile.TemporaryDirectory() as td:
            cat = Path(td) / "cat.json"
            cat.write_text(json.dumps({"entries": [
                {"id": "a", "title": "A", "view_count": 1000, "duration": 60,
                 "upload_date": "20261214"},
                {"id": "b", "title": "B", "view_count": 100, "duration": 60,
                 "upload_date": "20261214"},
                {"id": "c", "title": "C", "view_count": None}]}))
            env = smi("catalogue", str(cat), "--reference", "2026-12-24T00:00:00")
            self.assertEqual(env["schema"], "smi/1")
            self.assertTrue(env["deterministic"])
            self.assertIsNone(env["interpretation"])
            self.assertTrue(env["provenance"]["inputs"][0]["sha256"])
            d = env["data"]
            self.assertEqual(d["n"], 2)
            self.assertEqual(d["median_views"], 550)
            self.assertEqual(d["videos"][0]["x_median"], 1.82)
            self.assertEqual(d["videos"][0]["views_per_day"], 100.0)


class TestComments(unittest.TestCase):
    def test_coverage(self):
        with tempfile.TemporaryDirectory() as td:
            com = Path(td) / "v.info.json"
            com.write_text(json.dumps({"comment_count": 36, "comments": [
                {"id": "1", "parent": "root"}, {"id": "2", "parent": "root"},
                {"id": "3", "parent": "1"}]}))
            d = smi("comments", str(com))["data"]
            self.assertEqual(d, {"pulled": 3, "parents": 2,
                                 "declared_comment_count": 36,
                                 "coverage": 0.0833})


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestVideo(unittest.TestCase):
    def test_hard_cut_and_loudness(self):
        with tempfile.TemporaryDirectory() as td:
            vid = Path(td) / "t.mp4"
            # 4s: red 2s then blue 2s -> exactly one hard scene cut ~2s
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y",
                 "-f", "lavfi", "-i", "color=red:s=320x180:r=10:d=2",
                 "-f", "lavfi", "-i", "color=blue:s=320x180:r=10:d=2",
                 "-f", "lavfi", "-i", "sine=frequency=440:d=4",
                 "-filter_complex", "[0][1]concat=n=2:v=1:a=0[v]",
                 "-map", "[v]", "-map", "2", "-shortest", str(vid)],
                check=True)
            env = smi("video", str(vid))
            self.assertEqual(env["schema"], "smi/1")
            self.assertIsNone(env["interpretation"])
            d = env["data"]
            self.assertAlmostEqual(d["duration_s"], 4, delta=0.2)
            self.assertEqual(len(d["scene_cuts_s"]), 1)
            self.assertAlmostEqual(d["scene_cuts_s"][0], 2, delta=0.3)
            # freezedetect under-reports a freeze running to EOF (known limit)
            self.assertIsNotNone(d["loudness_lufs"])
            self.assertGreaterEqual(d["freeze_fraction"], 0.5)


if __name__ == "__main__":
    unittest.main()
