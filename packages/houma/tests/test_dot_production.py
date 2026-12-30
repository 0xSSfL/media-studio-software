"""Dot production import tests: config/job/audio + module behaviour.

Cast-dependent tests run only when HOUMA_ASSETS points at a real cast
tree (media is not in git); everything else runs in a clean checkout.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
DOT = ROOT / "dot"
sys.path.insert(0, str(DOT))
import audio_timing  # noqa: E402
import config  # noqa: E402
import job  # noqa: E402

HAS_FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")
try:
    import PIL  # noqa: F401
    import numpy  # noqa: F401
    HAS_IMAGING = True
except ImportError:
    HAS_IMAGING = False
CAST = None
if os.environ.get("HOUMA_ASSETS"):
    try:
        CAST = config.cast_root()
    except FileNotFoundError:
        CAST = None


class TestConfig(unittest.TestCase):
    def test_cast_root_layouts(self):
        with tempfile.TemporaryDirectory() as tmp:
            cast = Path(tmp) / "houma-excellence"
            (cast / "production").mkdir(parents=True)
            (cast / "assets-v2").mkdir()
            (cast / "production/renderer.py").write_text("")
            (cast / "assets-v2/manifest.json").write_text("{}")
            (cast / "assets-v2/part.png").write_bytes(b"png")
            for value in (str(cast), tmp):
                with mock.patch.dict(os.environ, {"HOUMA_ASSETS": value}):
                    self.assertEqual(config.cast_root(), cast)
            with mock.patch.dict(os.environ, {"HOUMA_ASSETS": tmp}):
                self.assertEqual(config.art_dir(), Path(tmp) / "art")

    def test_missing_cast_and_blender_are_honest(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"HOUMA_ASSETS": tmp}):
                with self.assertRaises(FileNotFoundError):
                    config.cast_root()
                with self.assertRaises(FileNotFoundError):
                    config.plate_path("cafe_wide.png")
        with mock.patch.dict(os.environ, {"BLENDER_BIN": "/nonexistent/bl"}):
            with self.assertRaises(FileNotFoundError):
                config.blender_bin()


class TestJob(unittest.TestCase):
    def test_plan_and_deterministic_manifest(self):
        shards = job.plan_shards(96, 48)
        self.assertEqual([s["frames"] for s in shards], [48, 48])
        self.assertEqual(job.plan_shards(100, 48)[-1]["frames"], 4)
        spec = {"b": 1, "a": [1, 2]}
        self.assertEqual(job.manifest(spec, shards),
                         job.manifest({"a": [1, 2], "b": 1}, shards))
        with self.assertRaises(ValueError):
            job.plan_shards(0, 48)

    def test_receipt_resume_skip_and_invalidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            shard = job.plan_shards(48, 48)[0]
            f = Path(tmp) / "H-00.mp4"
            f.write_bytes(b"frames")
            self.assertFalse(job.shard_done(f, "job1", shard))
            job.write_receipt(f, "job1", shard)
            self.assertTrue(job.shard_done(f, "job1", shard))
            self.assertFalse(job.shard_done(f, "other-job", shard))
            f.write_bytes(b"tampered")
            self.assertFalse(job.shard_done(f, "job1", shard),
                             "hash mismatch must re-render, never skip")


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe required")
class TestAudioTiming(unittest.TestCase):
    def _stem(self, tmp, name, source):
        out = Path(tmp) / name
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                        "-i", source, "-c:a", "pcm_s16le", str(out)],
                       check=True)
        return out

    def test_silent_never_publishable_and_hash_keyed(self):
        with tempfile.TemporaryDirectory() as tmp:
            tone = self._stem(tmp, "a.wav", "sine=frequency=440:duration=1")
            silent = self._stem(tmp, "b.wav", "anullsrc=r=48000:cl=mono:d=2")
            result = audio_timing.timing([("amin", tone), ("hassan", silent)])
            self.assertFalse(result["publishable"])
            self.assertEqual(result["silent_stems"], ["hassan"])
            self.assertAlmostEqual(result["entries"][0]["duration_seconds"],
                                   1.0, delta=0.05)
            self.assertAlmostEqual(result["entries"][1]["start_seconds"],
                                   1.0, delta=0.05)
            # Same filename, different take -> different key (no stale timing).
            self._stem(tmp, "a.wav", "sine=frequency=880:duration=1")
            again = audio_timing.timing([("amin", tone), ("hassan", silent)])
            self.assertNotEqual(result["key"], again["key"])
            voiced = audio_timing.timing([tone])
            self.assertFalse(voiced["publishable"])
            self.assertTrue(voiced["all_stems_non_silent"])


@unittest.skipUnless(HAS_IMAGING, "Pillow/numpy required")
class TestDotModules(unittest.TestCase):
    def test_all_modules_compile(self):
        import py_compile
        for p in sorted(DOT.glob("*.py")):
            py_compile.compile(str(p), doraise=True)

    def test_props2_anchors_and_draw(self):
        import props2
        from PIL import Image
        a = props2.anchors("glass", (200, 300), 100, fill=.5)
        self.assertLess(a["rim"][1], 300)
        frame = Image.new("RGBA", (400, 400))
        props2.draw_prop(frame, "table", (200, 380), 300)
        props2.draw_drip(frame, 0.4, (200, 50), (200, 300))
        self.assertIsNotNone(frame.getbbox())

    def test_cinema2_and_weather(self):
        from cinema2 import CinemaFrame
        from exterior_weather import wet_cobbles
        from PIL import Image
        plate = Image.new("RGB", (320, 180), (120, 90, 60))
        cinema = CinemaFrame(plate, preset="cafe")
        frame = cinema.start()
        tile = Image.new("RGBA", (60, 120), (200, 60, 60, 255))
        cinema.actor(frame, tile, (100, 40), feet=[(120, 160), (145, 160)])
        before = frame.copy()
        wet_cobbles(frame, 1.0)
        self.assertNotEqual(list(frame.getdata()), list(before.getdata()))

    def test_cafe_projection_from_stage_json(self):
        import cafe_projection
        stage = {"wide": {"P": [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 1]],
                          "lights": {"amber": [0, 0, 2]}}}
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "cafe_stage.json"
            p.write_text(json.dumps(stage))
            with mock.patch.dict(os.environ, {"HOUMA_STAGE_JSON": str(p)}):
                self.assertEqual(cafe_projection.project("wide", (0.5, 0.25, 0)),
                                 (0.5, 0.25))
                self.assertEqual(cafe_projection.ground("wide", (0.5, 0.25)),
                                 (0.5, 0.25, 0.0))

    def test_cafe_textures_make(self):
        import cafe_textures
        with tempfile.TemporaryDirectory() as tmp:
            out = cafe_textures.make(Path(tmp) / "cafe_maps")
            self.assertEqual(len(list(out.glob("*.jpg"))), 8)


@unittest.skipUnless(CAST, "HOUMA_ASSETS cast tree required")
class TestCastPipeline(unittest.TestCase):
    def test_performance_faces_look_draw_actor(self):
        import performance as P
        from character_faces import mount
        from character_look import install
        from PIL import Image
        mount(P)
        install(P, preset="cafe")
        tile = Image.new("RGBA", (840, 780))
        result = P.draw_actor(
            tile, "amin", 420, 690, 600,
            P.Pose(expr="tracking", gaze=(.5, 0), mouth=.5,
                   grips={"right": (560, 420)}))
        self.assertIsNotNone(tile.getbbox())
        self.assertIn("right", result["grips"])
        x, pose = P.floor_reach("amin", 420, 690, 600, (640, 660))
        self.assertTrue(pose.grips)

    def test_substitute_plate_native_rasters(self):
        import proof
        for fmt, size in proof.NATIVE.items():
            plate, name = proof.substitute_plate(fmt)
            self.assertEqual(plate.size, size)
            self.assertIn("cafe-corner", name)


if __name__ == "__main__":
    unittest.main()

class WalkTest(unittest.TestCase):
    def test_walk_stance_pinned_and_approach(self):
        import walk
        for i in range(24):
            pose = walk.walk_pose(i / 24)
            stances = [f for f in (pose["left"], pose["right"]) if f[2]]
            self.assertEqual(len(stances), 1)
            self.assertEqual(stances[0][1], 0.0)
        self.assertGreaterEqual(walk.approach(0.5, "souad")["steps"], 4)
