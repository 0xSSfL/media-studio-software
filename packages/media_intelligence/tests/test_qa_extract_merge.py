#!/usr/bin/env python3
"""Tests for qa_runner.py, extract-scenes.sh, merge_score.py.

Stdlib only; ffmpeg-dependent tests skip gracefully when ffmpeg is absent.
merge_score runs on a tiny synthetic dataset built in a temp dir (the real
research TSVs are not bundled with this package)."""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def run(*a, **kw):
    return subprocess.run(a, capture_output=True, text=True, **kw)


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestQaRunner(unittest.TestCase):
    def test_json_report_on_generated_clip(self):
        with tempfile.TemporaryDirectory() as td:
            vid = Path(td) / "t.mp4"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y",
                 "-f", "lavfi", "-i", "color=black:s=320x180:r=10:d=2",
                 "-f", "lavfi", "-i", "sine=frequency=440:d=2",
                 "-shortest", str(vid)], check=True)
            r = run(sys.executable, str(PKG / "qa_runner.py"), str(vid),
                    "--cuts", "0,1")
            self.assertEqual(r.returncode, 0, r.stderr)
            rep = json.loads(r.stdout)
            self.assertTrue(rep["sha256"])
            self.assertAlmostEqual(rep["probe"]["duration"], 2, delta=0.3)
            self.assertIn("input_i", rep["loudnorm"])
            self.assertTrue(rep["black"], "black clip should trip blackdetect")
            self.assertIn("motion", rep)  # metrics, or numpy-missing error
            if "frames" in rep["motion"]:
                # fps is probed from the file (10fps fixture), not the
                # old assumed-30 default; black frames are duplicates.
                self.assertAlmostEqual(rep["motion"]["fps_used"], 10,
                                       delta=0.1)
                self.assertEqual(rep["motion"]["fps_source"], "probed")
                self.assertGreater(rep["motion"]["dup_lt0p05_total"], 0)

    def test_scan_and_loudnorm_failures_are_visible(self):
        # 2026-12-25 review: scan() returned [] when ffmpeg failed,
        # indistinguishable from "no detections".
        sys.path.insert(0, str(PKG))
        import qa_runner
        missing = str(Path(tempfile.gettempdir()) / "qa-no-such-file.mp4")
        hits = qa_runner.scan(missing, "null", "error")
        self.assertTrue(hits and hits[0].startswith("ERROR:"), hits)
        self.assertIn("error", qa_runner.loudnorm(missing))
        with self.assertRaises(RuntimeError):
            qa_runner.probe(missing)


class TestExtractScenes(unittest.TestCase):
    SCRIPT = PKG / "extract-scenes.sh"

    def test_syntax(self):
        r = run("bash", "-n", str(self.SCRIPT))
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_help(self):
        r = run("bash", str(self.SCRIPT), "--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Usage:", r.stdout)

    def test_arg_guard(self):
        r = run("bash", str(self.SCRIPT))
        self.assertEqual(r.returncode, 2)
        self.assertIn("Usage:", r.stderr)


LANE_COLS = ["channel", "handle", "url", "market", "language", "category",
             "subs", "videos", "median_or_top_views", "cadence", "duration",
             "character_system", "production_signals", "relevance_score",
             "evidence_url", "confidence", "notes"]
CONS_COLS = ["channel", "handle", "url", "market", "language", "category",
             "source_databases", "subs", "videos", "median_views",
             "top_views", "relevance", "deep_re_status", "confidence"]


def write_tsv(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, delimiter="\t")
        w.writeheader()
        w.writerows(rows)


class TestMergeScore(unittest.TestCase):
    def test_help(self):
        r = run(sys.executable, str(PKG / "merge_score.py"), "--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--base-dir", r.stdout)

    def test_synthetic_round(self):
        with tempfile.TemporaryDirectory() as td:
            base, out = Path(td) / "in", Path(td) / "out"
            (base / "inputs").mkdir(parents=True)
            write_tsv(base / "consolidated-channels.tsv", CONS_COLS, [
                {"channel": "Example Story", "handle": "@example",
                 "url": "https://www.youtube.com/@example", "market": "MA",
                 "language": "Darija", "category": "animated story",
                 "source_databases": "test", "subs": "100K", "videos": "50",
                 "median_views": "median 80K", "top_views": "500K",
                 "relevance": "5", "deep_re_status": "discovery-only",
                 "confidence": "high"}])
            for lane in ("moroccan-mena", "western", "asian"):
                write_tsv(base / f"{lane}.tsv", LANE_COLS, [])
            write_tsv(base / "inputs" / "resolved.tsv",
                      ["evidence_url", "resolved_channel", "resolved_handle",
                       "resolved_channel_id", "resolved_subs", "sample_views",
                       "sample_date", "sample_dur", "identity_status", "source"],
                      [])
            write_tsv(base / "inputs" / "channel_subs.tsv",
                      ["handle", "subs", "channel_id"], [])
            (base / "inputs" / "web-resolutions.json").write_text("{}")
            (base / "inputs" / "SCORED-60.template.md").write_text(
                "# Scored\n{{COUNTS_TABLE}}\n{{RANKED_TABLE}}\n"
                "{{COVERAGE}}\n{{RESERVES}}\n")
            r = run(sys.executable, str(PKG / "merge_score.py"),
                    "--base-dir", str(base), "--out-dir", str(out))
            self.assertEqual(r.returncode, 0, r.stderr)
            summary = json.loads(r.stdout)  # single JSON object on stdout
            self.assertEqual(summary["counts"]["merged"], 1)
            self.assertEqual(summary["outputs"]["merged_rows"], 1)
            self.assertIn("@example",
                          (out / "merged-channels.tsv").read_text())
            self.assertIn("Example Story", (out / "SCORED-60.md").read_text())


if __name__ == "__main__":
    unittest.main()
