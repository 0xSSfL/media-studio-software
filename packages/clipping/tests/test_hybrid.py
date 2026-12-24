#!/usr/bin/env python3
"""Tests for the de-hardcoded hybrid prefilter core (stdlib only).
Run: python3 -m unittest discover -s tests -v  (from package root)"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import hybrid


class TestWindowsPickIou(unittest.TestCase):
    def test_windows(self):
        self.assertEqual(hybrid.windows(30, step=10, win=14),
                         [(0.0, 14.0), (10.0, 24.0)])
        self.assertEqual(hybrid.windows(10, win=14), [])

    def test_pick_min_gap_chronological(self):
        scored = [(0.9, 0, 14), (0.8, 5, 19), (0.7, 30, 44), (0.6, 60, 74)]
        self.assertEqual(hybrid.pick(scored, k=2, min_gap=10),
                         [(0.9, 0, 14), (0.7, 30, 44)])

    def test_iou(self):
        self.assertEqual(hybrid.iou([(1, 0, 10)], [(1, 5, 15)]), 0.333)
        self.assertEqual(hybrid.iou([(1, 0, 10)], [(1, 20, 30)]), 0.0)
        self.assertEqual(hybrid.iou([], []), 0)


class TestScores(unittest.TestCase):
    def test_mm_score_loud_beats_quiet_and_bounded(self):
        loud = hybrid.mm_score([-10.0] * 28, [6.0] * 28, [1] * 28, 0, 14)
        quiet = hybrid.mm_score([-60.0] * 28, [0.0] * 28, [0] * 28, 0, 14)
        self.assertGreater(loud, quiet)
        self.assertLessEqual(loud, 1.0)
        self.assertEqual(hybrid.mm_score([], [], [], 0, 14), 0.0)

    def test_sem_score_keywords_configurable(self):
        segs = [{"start": 0, "end": 10,
                 "text": "Why is distribution the secret? 100 videos!"}]
        sc, txt = hybrid.sem_score(segs, 0, 14)
        self.assertGreater(sc, 0.3)
        self.assertIn("secret", txt)
        sc_none, _ = hybrid.sem_score(segs, 0, 14, keywords=[])
        self.assertLess(sc_none, sc)
        # s/e key aliases accepted
        sc2, _ = hybrid.sem_score(
            [{"s": 0, "e": 10, "text": segs[0]["text"]}], 0, 14)
        self.assertEqual(sc, sc2)


class TestCompareArms(unittest.TestCase):
    def setUp(self):
        # 120 s at 2 Hz; loud/active burst at 60-80 s
        self.db = [-50.0] * 240
        self.motion = [0.5] * 240
        self.cuts = [0] * 240
        for i in range(120, 160):
            self.db[i] = -12.0
            self.motion[i] = 8.0
        self.cuts[130] = 1
        self.segs = [
            {"start": 2, "end": 12, "text": "calm introduction words here"},
            {"start": 62, "end": 76,
             "text": "Never do this secret mistake, 100 people failed!"},
        ]

    def test_with_segments_all_arms(self):
        r = hybrid.compare_arms(120, self.db, self.motion, self.cuts,
                                self.segs)
        for arm in ("A_transcript", "B_multimodal", "C_hybrid"):
            self.assertTrue(r["arms"][arm]["picks"], arm)
        # multimodal arm finds the burst
        starts = [p["start"] for p in r["arms"]["B_multimodal"]["picks"]]
        self.assertTrue(any(46 <= s <= 80 for s in starts), starts)
        self.assertIn("candidates", r["arms"]["C_hybrid"])
        self.assertTrue(r["agreement_iou"])

    def test_without_segments_labels_degradation(self):
        r = hybrid.compare_arms(120, self.db, self.motion, self.cuts)
        self.assertIn("skipped", r["arms"]["A_transcript"])
        self.assertIn("note", r["arms"]["C_hybrid"])
        self.assertTrue(r["arms"]["B_multimodal"]["picks"])

    def test_cli_signals_json(self):
        with tempfile.TemporaryDirectory() as d:
            sig = Path(d) / "signals.json"
            out = Path(d) / "out.json"
            sig.write_text(json.dumps(
                {"duration": 120, "db": self.db, "motion": self.motion,
                 "cuts": self.cuts}))
            rc = hybrid.main(["--signals", str(sig), "--out", str(out)])
            self.assertEqual(rc, 0)
            result = json.loads(out.read_text())
            self.assertEqual(result["duration"], 120.0)
            self.assertTrue(result["arms"]["B_multimodal"]["picks"])


if __name__ == "__main__":
    unittest.main()
