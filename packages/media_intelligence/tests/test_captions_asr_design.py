#!/usr/bin/env python3
"""Tests for captions.py / asr.py / design.py.

Stdlib only: these must pass without faster-whisper, numpy or Pillow
installed (optional imports are lazy by design)."""
import array
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, PKG / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestCaptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cap = load("captions")

    def test_ts(self):
        self.assertEqual(self.cap.ts(0), "0:00:00.00")
        self.assertEqual(self.cap.ts(65.5), "0:01:05.50")
        self.assertEqual(self.cap.ts(3723.25), "1:02:03.25")

    def test_build_ass_defaults_and_override(self):
        ass = self.cap.build_ass(
            [{"start": 0, "end": 1.5, "text": "مرحبا\nبالعالم"},
             {"start": 2, "end": 3, "text": "hook", "style": "Hook"}])
        self.assertIn("PlayResX: 1280", ass)
        self.assertIn("Style: Cap,Noto Sans Arabic,44,", ass)
        self.assertIn("Dialogue: 0,0:00:00.00,0:00:01.50,Cap,,0,0,0,,مرحبا\\Nبالعالم", ass)
        self.assertIn(",Hook,,", ass)
        ass2 = self.cap.build_ass([], {"width": 1920, "font": "DejaVu Sans"})
        self.assertIn("PlayResX: 1920", ass2)
        self.assertIn("Style: Cap,DejaVu Sans,44,", ass2)

    def test_cli_json_summary(self):
        with tempfile.TemporaryDirectory() as td:
            inp, out = Path(td) / "in.json", Path(td) / "out.ass"
            inp.write_text(json.dumps([{"start": 0, "end": 1, "text": "hi"}]))
            r = subprocess.run([sys.executable, str(PKG / "captions.py"),
                                str(inp), str(out)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["captions"], 1)
            self.assertIn("Dialogue:", out.read_text())


class TestAsrConfig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.asr = load("asr")  # must import without faster-whisper/numpy

    def test_defaults_are_not_hardcoded_darija(self):
        cfg = self.asr.resolve_config({})
        self.assertIsNone(cfg["language"])
        self.assertIsNone(cfg["initial_prompt"])

    def test_darija_preset_and_cli_override(self):
        cfg = self.asr.resolve_config({"preset": "darija"})
        self.assertEqual(cfg["language"], "ar")
        self.assertIn("الدارجة", cfg["initial_prompt"])
        cfg = self.asr.resolve_config({"preset": "darija", "language": "fr"})
        self.assertEqual(cfg["language"], "fr")

    def test_config_file_section_and_unknown_preset(self):
        cfg = self.asr.resolve_config({}, {"language": "es", "beam_size": 5})
        self.assertEqual((cfg["language"], cfg["beam_size"]), ("es", 5))
        with self.assertRaises(ValueError):
            self.asr.resolve_config({"preset": "nope"})

    def test_load_wav_stdlib(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "t.wav"
            frames = array.array("h", [0, 16384, -16384, 32767])
            with wave.open(str(p), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(16000)
                w.writeframes(frames.tobytes())
            a = self.asr.load_wav(str(p))
            vals = [float(x) for x in a]
            self.assertEqual(len(vals), 4)
            self.assertAlmostEqual(vals[1], 0.5, places=3)
            self.assertAlmostEqual(vals[2], -0.5, places=3)

    def test_help_runs_without_optional_deps(self):
        r = subprocess.run([sys.executable, str(PKG / "asr.py"), "--help"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("--preset", r.stdout)


class TestDesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.design = load("design")  # must import without Pillow

    def test_wrap(self):
        class FakeDraw:
            def textlength(self, text, font=None):
                return len(text) * 10
        lines = self.design.wrap(FakeDraw(), "aa bb cc dd", None, 50)
        self.assertEqual(lines, ["aa bb", "cc dd"])

    def test_resolve_font(self):
        self.assertEqual(self.design.resolve_font([], "/x/font.ttf"), "/x/font.ttf")
        with self.assertRaises(FileNotFoundError):
            self.design.resolve_font(["/nonexistent/font.ttf"])

    def test_no_hardcoded_episode_footer(self):
        self.assertEqual(self.design.DEFAULTS["footer"], "")
        self.assertEqual(self.design.DEFAULTS["footer_l"], "")


if __name__ == "__main__":
    unittest.main()
