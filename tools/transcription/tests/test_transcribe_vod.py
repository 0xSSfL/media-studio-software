import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import transcribe_vod as tv


class ChunkPlan(unittest.TestCase):
    def test_eight_hour_vod(self):
        plan = tv.chunk_plan(30228, 3600)  # Vodka 2026-12-31 VOD length
        self.assertEqual(len(plan), 9)
        self.assertEqual(plan[0], (0, 0.0, 3600.0))
        self.assertEqual(plan[-1], (8, 28800.0, 30228.0))

    def test_short_clip_one_chunk(self):
        self.assertEqual(tv.chunk_plan(95, 3600), [(0, 0.0, 95.0)])

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            tv.chunk_plan(0, 3600)


class Routing(unittest.TestCase):
    def test_darija_tinyasr_fihria_first_whisper_verify(self):
        r = tv.route_plan("ar")
        self.assertEqual(r["first"], ["TinyASR", "fihrIA"])
        self.assertEqual(r["verify"], "faster-whisper")

    def test_english_whisper_direct(self):
        self.assertEqual(tv.route_plan("en")["first"], ["faster-whisper"])


class MergeRender(unittest.TestCase):
    def test_absolute_timestamps_sorted(self):
        parts = [
            {"segments": [{"start": 3661.0, "end": 3663.0, "text": "second"}]},
            {"segments": [{"start": 5.0, "end": 7.0, "text": "first"}]},
        ]
        rows = tv.merge_parts(parts)
        self.assertEqual([r["text"] for r in rows], ["first", "second"])
        out = tv.render_transcript(rows, ["header"])
        self.assertIn("# header", out)
        self.assertIn("[0:00:05] first", out)
        self.assertIn("[1:01:01] second", out)


class Resume(unittest.TestCase):
    def test_finished_chunk_not_redone(self):
        with tempfile.TemporaryDirectory() as d:
            part = {"index": 0, "start": 0, "end": 3600,
                    "detected_language": "ar",
                    "segments": [{"start": 1.0, "end": 2.0, "text": "salam"}]}
            with open(os.path.join(d, "part0-0-3600.json"), "w") as fh:
                json.dump(part, fh)
            # source does not exist: proves no ffmpeg/model work happened
            index, got, resumed = tv.transcribe_chunk(
                ("/nonexistent.mp4", 0, 0, 3600, d, tv.DEFAULTS))
            self.assertTrue(resumed)
            self.assertEqual(got["segments"][0]["text"], "salam")


if __name__ == "__main__":
    unittest.main()
