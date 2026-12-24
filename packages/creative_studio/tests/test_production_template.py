"""Production-template smoke tests (stdlib only).

Validate-only must work with no Pillow/ffmpeg; rendering without them
must fail gracefully (clear error, no traceback). The no-Pillow path is
simulated by blocking the PIL import via a stub module that raises.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
TEMPLATE = PKG / "production_template"
DEMO = TEMPLATE / "examples" / "demo-all-types.scene.json"


def run_render(args, env_extra=None):
    env = dict(os.environ)
    env.update(env_extra or {})
    return subprocess.run(
        [sys.executable, str(TEMPLATE / "render.py"), *args],
        capture_output=True, text=True, timeout=60, env=env)


class TestProductionTemplate(unittest.TestCase):
    def test_validate_only_demo(self):
        proc = run_render([str(DEMO), "--validate-only"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("VALID", proc.stdout)
        self.assertIn("5 scenes", proc.stdout)

    def test_validate_only_without_pillow(self):
        with tempfile.TemporaryDirectory() as td:
            stub = Path(td) / "PIL"
            stub.mkdir()
            (stub / "__init__.py").write_text(
                "raise ImportError('blocked for test')\n")
            proc = run_render([str(DEMO), "--validate-only"],
                              {"PYTHONPATH": td})
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("VALID", proc.stdout)
            # Rendering without Pillow: graceful error, no traceback.
            proc = run_render([str(DEMO), str(Path(td) / "out.mp4")],
                              {"PYTHONPATH": td})
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("Pillow", proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)

    def test_scene_schema_is_valid_json(self):
        schema = json.loads(
            (TEMPLATE / "scene.schema.json").read_text(encoding="utf-8"))
        self.assertIsInstance(schema, dict)
        demo = json.loads(DEMO.read_text(encoding="utf-8"))
        self.assertEqual(len(demo["scenes"]), 5)


if __name__ == "__main__":
    unittest.main()
