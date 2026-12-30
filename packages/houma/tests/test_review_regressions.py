"""Regression coverage for shared-tool defects; generated QA fixtures only."""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "dot"))
import audio_timing
import cli
import job
import proof
import scene_config
import view_keys

HAS_FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")
try:
    from PIL import Image  # noqa: F401
    import numpy  # noqa: F401
    HAS_IMAGING = True
except ImportError:
    HAS_IMAGING = False

@unittest.skipUnless(HAS_FFMPEG and HAS_IMAGING, "FFmpeg and imaging dependencies required")
class NativeGateRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        root = Path(cls.tmp.name)
        cls.landscape = root / "landscape.mp4"
        cls.portrait = root / "portrait.mp4"
        cls.crop = root / "crop.mp4"
        cls.invalid = root / "invalid.mp4"
        cls._fixture("testsrc2=size=1920x1080:rate=24", cls.landscape)
        cls._fixture("smptebars=size=1080x1920:rate=24", cls.portrait)
        cls._fixture("color=c=black:size=320x180:rate=12", cls.invalid)
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-threads", "1",
                        "-i", str(cls.landscape), "-filter_threads", "1",
                        "-vf", "crop=608:1080:656:0,scale=1080:1920:flags=bilinear,setsar=1",
                        "-an", "-c:v", "libx264", "-threads", "1",
                        "-preset", "ultrafast", "-crf", "10", "-pix_fmt", "yuv420p",
                        str(cls.crop)], check=True)

    @staticmethod
    def _fixture(source, target):
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi",
                        "-i", source, "-frames:v", "12", "-an", "-c:v", "libx264",
                        "-threads", "1", "-preset", "ultrafast", "-crf", "10",
                        "-vf", "setsar=1", "-pix_fmt", "yuv420p", str(target)], check=True)

    def _verify(self, h, v, frames=12, fps=24):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli.main(["verify-native", "--landscape", str(h),
                             "--portrait", str(v), "--frames", str(frames),
                             "--fps", str(fps)])
        return code, json.loads(buf.getvalue())

    def test_invalid_shape_rate_never_passes(self):
        code, report = self._verify(self.invalid, self.invalid)
        self.assertEqual(code, 1, report)
        self.assertFalse(report["ok"])

    def test_wrong_fps_never_passes(self):
        code, report = self._verify(self.landscape, self.portrait, fps=48)
        self.assertEqual(code, 1, report)
        self.assertFalse(report["ok"])

    def test_wrong_frame_count_never_passes(self):
        code, report = self._verify(self.landscape, self.portrait, frames=8)
        self.assertEqual(code, 1, report)
        self.assertFalse(report["ok"])

    def test_exact_mechanical_crop_rejected_despite_native_dimensions(self):
        code, report = self._verify(self.landscape, self.crop)
        self.assertEqual(code, 1, report)
        self.assertFalse(report["ok"])

    def test_independently_composed_native_pair_passes(self):
        code, report = self._verify(self.landscape, self.portrait)
        self.assertEqual(code, 0, report)
        self.assertTrue(report["ok"])

class FingerprintRegression(unittest.TestCase):
    def test_asset_code_atlas_plate_and_config_mutations_invalidate_receipt(self):
        self.assertTrue(hasattr(proof, "proof_spec"), "proof has no input-addressed job specification")
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            cast, art, implementation = root / "cast", root / "art", root / "implementation"
            paths = {
                cast / "assets-v2/manifest.json": b'{"parts":[]}',
                cast / "assets-v2/part.png": b"art",
                cast / "production/renderer.py": b"# renderer",
                cast / "environments/plates/02-cafe-corner-evening.webp": b"plate",
                art / "props2-atlas/table-32-09.png": b"atlas",
                implementation / "proof.py": b"# proof code",
                root / "requirements.txt": b"Pillow==13.0",
            }
            for path, data in paths.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            def spec(runtime=None):
                return proof.proof_spec(24, 12, cast=cast, art=art,
                                        implementation=implementation,
                                        requirements=root / "requirements.txt",
                                        runtime=runtime or {"python": "test 1"})
            initial = spec()
            shard = job.plan_shards(24, 12)[0]
            p = root / "H-00.mp4"
            p.write_bytes(b"previous valid frame shard")
            job.write_receipt(p, job.job_id(initial), shard)
            self.assertTrue(job.shard_done(p, job.job_id(spec()), shard))
            for path, data in paths.items():
                with self.subTest(path=path.name):
                    path.write_bytes(data + b" changed")
                    self.assertNotEqual(job.job_id(spec()), job.job_id(initial))
                    self.assertFalse(job.shard_done(p, job.job_id(spec()), shard))
                    path.write_bytes(data)
            self.assertFalse(job.shard_done(p, job.job_id(spec({"python": "test 2"})), shard))
            # A legacy v1 manifest has no source fingerprint, so cannot resume.
            old = {k: v for k, v in initial.items() if k != "inputs"}
            old["kind"] = "houma-dot-proof/1"
            self.assertNotEqual(job.job_id(initial), job.job_id(old))

@unittest.skipUnless(HAS_FFMPEG, "FFmpeg required")
class AudioTimingRegression(unittest.TestCase):
    def test_identity_covers_gap_and_names_and_never_authorizes_publication(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "signal.wav"
            with wave.open(str(p), "wb") as w:
                w.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
                w.writeframes(struct.pack("<1600h", *([2500, -2500] * 800)))
            a = audio_timing.timing([("A", p), ("B", p)], gap_seconds=0)
            b = audio_timing.timing([("A", p), ("B", p)], gap_seconds=1)
            c = audio_timing.timing([("C", p), ("B", p)], gap_seconds=0)
            self.assertNotEqual(a["key"], b["key"])
            self.assertNotEqual(a["key"], c["key"])
            self.assertAlmostEqual(b["entries"][1]["start_seconds"], 1.2)
            self.assertFalse(a["publishable"])
            self.assertTrue(a["all_stems_non_silent"])
            for gap in (-0.8, float("nan"), float("inf"), True, "1"):
                with self.subTest(gap=gap), self.assertRaises(ValueError):
                    audio_timing.timing([("A", p), ("B", p)], gap_seconds=gap)

class SvgRegression(unittest.TestCase):
    def test_compact_signed_numbers_get_explicit_separators(self):
        self.assertEqual(view_keys.blend_path("M0-1 L4-5", "M1 2 L9 10", .8),
                         "M0.800 1.400 L8.000 7.000")
    def test_nonfinite_contours_rejected(self):
        for bad in ("M1e999 0", "M0 1e999", "Mnan 0"):
            with self.subTest(path=bad), self.assertRaises(ValueError):
                view_keys.blend_path(bad, bad, .5)
    def test_positive_sign_is_part_of_svg_number(self):
        self.assertEqual(view_keys.blend_path("M+1+2", "M3 4", .5), "M2.000 3.000")

class SceneSchemaRegression(unittest.TestCase):
    def setUp(self):
        self.example = json.loads((ROOT / "examples/scene-config.example.json").read_text())
    def test_ascending_character_path_is_valid_but_liquid_must_descend(self):
        cfg = copy.deepcopy(self.example)
        anchors = cfg["formats"]["H"]["anchors"]
        anchors["stairs_path"] = [[.2,.8], [.5,.6]]
        self.assertFalse(scene_config.validate_scene_config(cfg))
        anchors["overflow_path"] = [[.2,.8], [.5,.6]]
        self.assertTrue(scene_config.validate_scene_config(cfg))
    def test_explicit_custom_liquid_role_must_descend(self):
        cfg = copy.deepcopy(self.example)
        spec = cfg["formats"]["H"]
        spec["anchors"]["custom_path"] = [[.2,.8], [.5,.6]]
        spec["liquid_paths"] = ["custom_path"]
        self.assertTrue(any("upward" in e for e in scene_config.validate_scene_config(cfg)))
    def test_structural_errors_are_reported_without_raising(self):
        edits = [
            (("clock",), "bad"), (("clock","start_frame_inclusive"), True),
            (("duration_seconds",), "6"),
            (("formats","H","dimensions"), 1920),
            (("formats","H","anchors"), []),
            (("shots",0,"id"), ["not hashable"]),
            (("shots",0,"formats"), "H"),
            (("shots",0,"contacts"), {}),
            (("voice_slots",), "bad"), (("voice_slots",0,"status"), []),
            (("publish_approved",), "true"),
        ]
        for path, value in edits:
            with self.subTest(path=path):
                cfg = copy.deepcopy(self.example)
                cur = cfg
                for key in path[:-1]:
                    cur = cur[key]
                cur[path[-1]] = value
                try:
                    errors = scene_config.validate_scene_config(cfg)
                except (AttributeError, TypeError, ValueError) as exc:
                    self.fail(f"malformed input raised {type(exc).__name__}: {exc}")
                self.assertTrue(errors, path)
    def test_malformed_contract_and_receipt_report_errors_not_exceptions(self):
        for obj, validator in (
            ({"schema":scene_config.CONTRACT_SCHEMA, "role":[],"benchmark":"bad","outputs":1}, scene_config.validate_specialist_contract),
            ({"schema":scene_config.RECEIPT_SCHEMA,"episode":"demo","owner_scope":"bad","native_masters":1},scene_config.validate_receipt),
        ):
            try:
                errors = validator(obj)
            except (AttributeError, TypeError, ValueError) as exc:
                self.fail(f"malformed input raised {type(exc).__name__}: {exc}")
            self.assertTrue(errors)
