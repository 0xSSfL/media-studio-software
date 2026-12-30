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


class TestCatalogueYouTubeGuard(unittest.TestCase):
    ENTRIES = [
        {"id": "yt:video:aaa", "title": "A", "view_count": 1000,
         "duration": 60, "upload_date": "20261214",
         "fetched_at": "2026-12-24T08:00:00+00:00"},
        {"id": "yt:video:bbb", "title": "B", "view_count": 100,
         "duration": 60, "upload_date": "20261214",
         "retention_expires_at": "2027-01-20T00:00:00+00:00"}]

    def _run(self, payload, config=None):
        with tempfile.TemporaryDirectory() as td:
            cat = Path(td) / "cat.json"
            cat.write_text(json.dumps(payload))
            argv = ["catalogue", str(cat), "--reference", "2026-12-24T00:00:00"]
            if config is not None:
                cfg = Path(td) / "config.json"
                cfg.write_text(json.dumps(config))
                argv += ["--config", str(cfg)]
            return smi(*argv)

    def test_yt_ids_raw_passthrough_no_derived(self):
        env = self._run({"entries": self.ENTRIES})
        d = env["data"]
        self.assertEqual(env["confidence"], "measured")
        self.assertEqual(d["derived_metrics"], "disabled")
        self.assertNotIn("median_views", d)
        self.assertNotIn("total_views", d)
        # input order preserved (no derived sorting), raw values intact
        self.assertEqual([v["id"] for v in d["videos"]],
                         ["yt:video:aaa", "yt:video:bbb"])
        for v in d["videos"]:
            self.assertNotIn("x_median", v)
            self.assertNotIn("views_per_day", v)
            self.assertTrue(v["retention_expires_at"])
        # fetched_at + 30d; explicit expiry passed through; earliest wins
        self.assertEqual(d["videos"][0]["retention_expires_at"],
                         "2027-01-23T08:00:00+00:00")
        self.assertEqual(d["videos"][1]["retention_expires_at"],
                         "2027-01-20T00:00:00+00:00")
        self.assertEqual(d["retention_expires_at"], "2027-01-20T00:00:00+00:00")

    def test_source_platform_fields_trigger_guard(self):
        for payload in (
                {"source": "youtube-data-api-v3", "entries": [
                    {"id": "x", "view_count": 5, "upload_date": "20261214"}]},
                {"entries": [{"id": "x", "platform": "YouTube",
                              "view_count": 5, "upload_date": "20261214"}]}):
            d = self._run(payload)["data"]
            self.assertEqual(d["derived_metrics"], "disabled")
            self.assertNotIn("median_views", d)
            self.assertTrue(d["videos"][0]["retention_expires_at"])

    def test_amendment_accepted_enables_labelled_derived(self):
        env = self._run({"entries": self.ENTRIES},
                        {"derived_metrics_amendment_accepted": True})
        d = env["data"]
        self.assertEqual(d["derived_metrics"], "ours-not-youtube")
        self.assertEqual(d["median_views"], 550)
        self.assertEqual(d["videos"][0]["x_median"], 1.82)
        self.assertTrue(d["retention_expires_at"])
        self.assertTrue(any("ours, not YouTube" in lim
                            for lim in env["limitations"]))

    def test_amendment_false_and_non_bool(self):
        d = self._run({"entries": self.ENTRIES},
                      {"youtube": {"derived_metrics_amendment_accepted": False}})["data"]
        self.assertEqual(d["derived_metrics"], "disabled")
        with tempfile.TemporaryDirectory() as td:
            cat = Path(td) / "cat.json"
            cat.write_text(json.dumps({"entries": self.ENTRIES}))
            cfg = Path(td) / "config.json"
            cfg.write_text(json.dumps(
                {"derived_metrics_amendment_accepted": "true"}))
            r = subprocess.run([sys.executable, str(SMI), "catalogue",
                                str(cat), "--config", str(cfg)],
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("must be boolean", r.stdout + r.stderr)

    def test_guard_bypass_variants(self):
        variants = [
            {"entries": [{"id": "YT:video:x", "view_count": 5}]},
            {"entries": [{"id": " youtube:video:x ", "view_count": 5}]},
            {"source": "You Tube API", "entries": [{"id": "x", "view_count": 5}]},
            {"source": {"platform": "youtube"},
             "entries": [{"id": "x", "view_count": 5}]},
            {"entries": [{"id": "x", "Source": ["youtube-data-api"],
                          "view_count": 5}]},
            {"entries": [{"id": "x", "platform": "yt", "view_count": 5}]},
            [{"id": "yt:video:x", "view_count": 5}],  # top-level list
            {"entries": [{"id": "plain", "view_count": 5},
                         {"id": "yt:video:x", "view_count": 6}]},  # mixed
        ]
        for payload in variants:
            d = self._run(payload)["data"]
            self.assertEqual(d["derived_metrics"], "disabled", payload)
            self.assertNotIn("median_views", d)

    def test_retention_passthrough_validated_and_clamped(self):
        d = self._run({"entries": [
            {"id": "yt:video:a", "view_count": 5,
             "retention_expires_at": "2099-01-01T00:00:00+00:00",
             "fetched_at": "2026-12-24T08:00:00+00:00"},
            {"id": "yt:video:b", "view_count": 5,
             "retention_expires_at": "never"},
            {"id": "yt:video:c", "view_count": 5,
             "retention_expires_at": 123,
             "fetched_at": "2026-12-24T08:00:00+05:00"}]})["data"]
        # far-future passthrough clamped to fetched_at + 30d
        self.assertEqual(d["videos"][0]["retention_expires_at"],
                         "2027-01-23T08:00:00+00:00")
        # garbage expiry ignored -> now+30d fallback (parseable, future)
        self.assertTrue(d["videos"][1]["retention_expires_at"] > "2026-12-24")
        # earliest compared as datetimes across tz offsets (03:00Z < 08:00Z)
        self.assertEqual(d["retention_expires_at"],
                         "2027-01-23T03:00:00+00:00")

    def test_config_conflict_errors(self):
        with tempfile.TemporaryDirectory() as td:
            cat = Path(td) / "cat.json"
            cat.write_text(json.dumps({"entries": self.ENTRIES}))
            cfg = Path(td) / "config.json"
            cfg.write_text(json.dumps({
                "derived_metrics_amendment_accepted": True,
                "youtube": {"derived_metrics_amendment_accepted": False}}))
            r = subprocess.run([sys.executable, str(SMI), "catalogue",
                                str(cat), "--config", str(cfg)],
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("conflicting", r.stdout + r.stderr)

    def test_retention_cap_unconditional_and_overflow_safe(self):
        for entry in (
                {"id": "yt:video:a", "view_count": 5,
                 "retention_expires_at": "2099-01-01T00:00:00+00:00"},
                {"id": "yt:video:a", "view_count": 5,
                 "fetched_at": "2099-01-01T00:00:00+00:00"},
                {"id": "yt:video:a", "view_count": 5,
                 "fetched_at": "9999-12-31T00:00:00+00:00"},
                {"id": "yt:video:a", "view_count": 5,
                 "retention_expires_at": "9999-12-31T23:00:00-05:00"}):
            d = self._run({"entries": [entry]})["data"]
            self.assertLess(d["retention_expires_at"], "2027-02-01", entry)
        for payload in (
                {"entries": [{"id": "yt :video:x", "view_count": 5}]},
                {"entries": [{"id": "https://youtu.be/x", "view_count": 5}]},
                {"metadata": {"source": "youtube"},
                 "entries": [{"id": "x", "view_count": 5}]},
                {"entries": [{"id": "x", " source ": "youtube",
                              "view_count": 5}]}):
            self.assertEqual(self._run(payload)["data"]["derived_metrics"],
                             "disabled", payload)

    def test_non_youtube_unchanged(self):
        d = self._run({"source": "own-export", "entries": [
            {"id": "a", "view_count": 1000, "upload_date": "20261214"},
            {"id": "b", "view_count": 100, "upload_date": "20261214"}]})["data"]
        self.assertEqual(d["median_views"], 550)
        self.assertNotIn("retention_expires_at", d["videos"][0])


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
            self.assertTrue(d["has_audio"])

    def test_silent_video_is_labelled_gap_not_failure(self):
        with tempfile.TemporaryDirectory() as td:
            vid = Path(td) / "silent.mp4"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y",
                 "-f", "lavfi", "-i", "color=black:s=320x180:r=10:d=1",
                 str(vid)], check=True)
            env = smi("video", str(vid))
            self.assertFalse(env["data"]["has_audio"])
            self.assertIsNone(env["data"]["loudness_lufs"])
            self.assertTrue(any("no audio stream" in x
                                for x in env["limitations"]))


if __name__ == "__main__":
    unittest.main()
