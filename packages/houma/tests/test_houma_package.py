"""Stdlib-only package tests: no restored media, Pillow or ffmpeg needed.

Guards the contracts a fresh agent relies on after a D18 restore:
217-part manifest shape, plate manifest, proposed branding config,
script compilability, and the no-media-in-git boundary.
"""
import ast
import json
import py_compile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SCRIPTS = [
    "production/renderer.py", "production/episode.py", "production/lines.py",
    "production/audio_synth.py", "production/extras.py",
    "production/make_voices.py", "repeatability/ep3.py",
    "assets-v2/build_assets_v2.py", "assets-v2/make_validation.py",
    "environments/build_plates.py", "branding/build_branding.py",
    "experiments/genuine-2p5d/genuine25d.py",
    "experiments/parallax-benchmark/bench.py",
]
MEDIA_EXT = {".mp4", ".mov", ".mkv", ".webm", ".mp3", ".wav", ".png",
             ".jpg", ".jpeg", ".webp", ".blend", ".zip", ".onnx", ".bin"}


class TestManifests(unittest.TestCase):
    def test_assets_manifest_217_parts(self):
        m = json.loads((ROOT / "assets-v2/manifest.json").read_text())
        self.assertEqual(len(m["parts"]), 217)
        counts = Counter(p["character"] for p in m["parts"])
        self.assertEqual(counts, {"amin": 54, "souad": 54, "hassan": 54,
                                  "taher": 53, "props": 2})
        self.assertEqual(sorted(m["characters"]),
                         ["amin", "hassan", "souad", "taher"])
        for p in m["parts"]:
            self.assertTrue(p["file"].endswith(".png"), p)
            self.assertIn("pivot_px", p)

    def test_environments_manifest(self):
        e = json.loads((ROOT / "environments/manifest.json").read_text())
        self.assertEqual(e["size"], [1152, 2048])
        self.assertEqual([p["id"] for p in e["plates"]],
                         ["01-street-hanout-wide", "02-cafe-corner",
                          "03-apartment-entrance", "04-bakery-barber"])

    def test_branding_proposed_not_approved(self):
        t = json.loads((ROOT / "branding/brand-tokens.json").read_text())
        self.assertEqual(t["status"], "proposed")
        self.assertFalse(t["name"]["slug_verified"])
        p = json.loads(
            (ROOT / "branding/channel-profile.houma.proposed.json").read_text())
        self.assertIn("status", p)


class TestScripts(unittest.TestCase):
    def test_scripts_compile(self):
        for rel in SCRIPTS:
            py_compile.compile(str(ROOT / rel), doraise=True)

    def test_ep2_lines_table(self):
        tree = ast.parse((ROOT / "production/lines.py").read_text())
        assigns = {n.targets[0].id: n.value for n in tree.body
                   if isinstance(n, ast.Assign)}
        self.assertEqual(len(assigns["LINES"].elts), 47)
        self.assertEqual(len(assigns["VOICES"].keys), 4)

    def test_no_media_in_package(self):
        bad = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*")
               if p.is_file() and p.suffix.lower() in MEDIA_EXT]
        self.assertEqual(bad, [])

    def test_no_restricted_skill_code(self):
        self.assertFalse((ROOT / "experiments/skill").exists())
        for rel in SCRIPTS:
            self.assertNotIn("paullabs", (ROOT / rel).read_text())


if __name__ == "__main__":
    unittest.main()
