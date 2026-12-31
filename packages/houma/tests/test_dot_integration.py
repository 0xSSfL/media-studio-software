"""Dot-integration increment tests: scene config, contracts, gate, CLI."""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import packaging_gate  # noqa: E402
import scene_config  # noqa: E402

EXAMPLE = json.loads((ROOT / "examples/scene-config.example.json").read_text())


class TestSceneConfig(unittest.TestCase):
    def test_example_valid(self):
        self.assertEqual(scene_config.validate_scene_config(EXAMPLE), [])

    def test_crop_is_not_native(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["formats"]["V"]["dimensions"] = [607, 1080]
        self.assertTrue(any("native" in e for e in
                            scene_config.validate_scene_config(cfg)))

    def test_clock_span_must_match_duration(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["clock"]["end_frame_exclusive"] = 100
        cfg["shots"][0]["end_frame_exclusive"] = 100
        self.assertTrue(any("clock span" in e for e in
                            scene_config.validate_scene_config(cfg)))

    def test_upward_liquid_path_rejected(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["formats"]["H"]["anchors"]["overflow_path"] = [[0.8, 0.7], [0.8, 0.6]]
        self.assertTrue(any("upward" in e for e in
                            scene_config.validate_scene_config(cfg)))

    def test_unsolved_contact_rejected(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["shots"][0]["contacts"][0]["solved"] = False
        self.assertTrue(any("solved" in e for e in
                            scene_config.validate_scene_config(cfg)))

    def test_silent_voice_never_publishable(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["publish_approved"] = True
        self.assertTrue(scene_config.validate_scene_config(cfg))

    def test_anchor_math(self):
        self.assertEqual(scene_config.anchor_to_pixel([0.5, 0.25], 1920, 1080),
                         (960.0, 270.0))
        self.assertEqual(scene_config.expected_frames(72, 24), 1728)

    def test_shard_compatibility(self):
        good = [{"codec": "h264", "width": 1920, "height": 1080, "fps": 24,
                 "has_audio": False, "frames": 864}] * 2
        self.assertEqual(scene_config.check_shard_compatibility(good), [])
        bad = [good[0], dict(good[0], width=1080, height=1920)]
        self.assertTrue(scene_config.check_shard_compatibility(bad))


class TestContractReceipt(unittest.TestCase):
    def test_contract(self):
        c = {"schema": "houma-specialist-contract/1", "mission": "m",
             "role": "world", "authorized_read_paths": ["a"],
             "isolated_write_paths": ["b"],
             "outputs": [{"path": "x.png", "verification": "open+decode"}],
             "constraints": ["G0"]}
        self.assertEqual(scene_config.validate_specialist_contract(c), [])
        c["role"] = "nobody"
        self.assertTrue(scene_config.validate_specialist_contract(c))

    def test_receipt_silent_not_publishable(self):
        r = {"schema": "houma-production-receipt/1", "episode": "e",
             "publish_approved": True,
             "native_masters": [{"format": "H", "raster": [1920, 1080],
                                 "expected_frames": 1728,
                                 "decoded_frames": 1728,
                                 "technical_status": "pass", "sha256": "x",
                                 "audio_status": "silent"}]}
        self.assertTrue(any("silent" in e for e in
                            scene_config.validate_receipt(r)))


class TestGatePure(unittest.TestCase):
    MEASURED = {"codec": "h264", "width": 1920, "height": 1080, "fps": 24.0,
                "frames": 144, "duration_seconds": 6.0, "has_audio": True,
                "audio_sample_rate": 48000}

    def test_pass(self):
        self.assertEqual(packaging_gate.check(
            self.MEASURED, fmt="H", fps=24, expected_frames=144,
            audio="silent-slot"), [])

    def test_invalid_intent_never_passes(self):
        for kw in ({"fps":float("nan")},{"expected_duration":float("nan")},
                   {"fps":float("inf")},{"expected_frames":True},{"expected_frames":0},
                   {"audio":"unknown"}):
            self.assertTrue(packaging_gate.check(self.MEASURED, **kw),kw)

    def test_failures(self):
        issues = packaging_gate.check(
            dict(self.MEASURED, width=1080, frames=100), fmt="H",
            expected_frames=144)
        self.assertEqual(len(issues), 2)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                     "ffmpeg/ffprobe required")
class TestGateFixture(unittest.TestCase):
    def _make(self, tmp, w=320, h=180):
        out = Path(tmp) / "m.mp4"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi",
             "-i", f"color=c=black:s={w}x{h}:r=24:d=1",
             "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-shortest",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
             str(out)], check=True)
        return out

    def test_gate_and_package_pass_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = self._make(tmp)
            ok = packaging_gate.evaluate(
                src, fps=24, expected_frames=24, audio="silent-slot")
            self.assertTrue(ok["ok"], ok)
            bad = packaging_gate.package(src, Path(tmp) / "pkg", fmt="H")
            self.assertFalse(bad["ok"])
            self.assertFalse((Path(tmp) / "pkg").exists(),
                             "FAIL must package nothing")
            good = packaging_gate.package(
                src, Path(tmp) / "pkg2", fps=24, expected_frames=24)
            self.assertTrue(good["ok"], good)
            self.assertTrue(Path(good["evidence"]).is_file())

    def test_existing_package_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=self._make(tmp); out=Path(tmp)/"existing";out.mkdir()
            marker=out/"m.mp4";marker.write_bytes(b"approved")
            with self.assertRaises(FileExistsError):
                packaging_gate.package(src,out,fps=24,expected_frames=24)
            self.assertEqual(marker.read_bytes(),b"approved")

    def test_cli_json_envelope(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "cli.py"), "validate-scene",
             str(ROOT / "examples/scene-config.example.json")],
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(json.loads(proc.stdout)["ok"])


if __name__ == "__main__":
    unittest.main()
