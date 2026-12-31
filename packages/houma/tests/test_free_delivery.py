"""Free Delivery integration tests.

Asset-free tests always run. Cast-gated tests need HOUMA_ASSETS pointing
at a root with art/ + houma-excellence/ (media is never in git) and are
skipped, not failed, without it.
"""
import math
import os
import sys
import unittest
from pathlib import Path

DOT = Path(__file__).resolve().parents[1] / "dot"
sys.path.insert(0, str(DOT))


class TestGround(unittest.TestCase):
    def test_stair_contact_discrete_body_smooth(self):
        from ground import SupportGround
        g = SupportGround.stairs(x0=100, y0=900, tread_px=120, riser_px=60, steps=6)
        # contact snaps onto a tread (y is a tread height, never diagonal)
        for x in range(120, 800, 37):
            cx, cy = g.contact(x)
            self.assertIn(round(cy), [900 - 60 * i for i in range(6)])
        # body_y interpolates between tread centres
        ys = [g.body_y(x) for x in range(160, 760, 40)]
        self.assertTrue(all(b <= a + 1e-9 for a, b in zip(ys, ys[1:])))
        self.assertGreater(g.pitch_px(), 0)

    def test_from_camera_meta(self):
        from ground import SupportGround
        meta = {"supports": [{"front_uv": [[0.1, 0.8], [0.2, 0.8]]},
                             {"front_uv": [[0.2, 0.7], [0.3, 0.7]]}]}
        g = SupportGround.from_camera_meta(meta, 1920, 1080)
        cx, cy = g.contact(0.15 * 1920)
        self.assertAlmostEqual(cy, 0.8 * 1080, delta=2)


class TestPropKit(unittest.TestCase):
    def test_box_anchors_independent_rotation(self):
        from prop_kit import anchors_from_3d, box_anchors3d, project3
        a = anchors_from_3d(box_anchors3d(), (960, 800), 600, angle=0, yaw=0)
        # grip_left x = base + width * projected x, computed independently
        px, py = project3((-0.47, 0.0, 0.10), 0)
        self.assertAlmostEqual(a["grip_left"][0], 960 + 600 * px, places=6)
        self.assertAlmostEqual(a["grip_left"][1], 800 + 600 * py, places=6)
        self.assertLess(a["grip_left"][0], a["grip_right"][0])

    def test_door_swing_handle_moves(self):
        from prop_kit import door_anchors
        closed = door_anchors((400, 900), 300, 700, swing_deg=0)
        open_ = door_anchors((400, 900), 300, 700, swing_deg=80)
        self.assertGreater(closed["handle"][0], open_["handle"][0])
        self.assertEqual(closed["hinge_bottom"], (400.0, 900.0))

    def test_draw_box_prop_returns_anchors_and_pixels(self):
        from PIL import Image
        from prop_kit import draw_box_prop
        im = Image.new("RGBA", (960, 540), (0, 0, 0, 0))
        a = draw_box_prop(im, (480, 430), 420, yaw=25)
        self.assertIn("grip_left", a)
        self.assertIsNotNone(im.getbbox())


class TestCarryMath(unittest.TestCase):
    def test_load_track_lift_rotate_tilt(self):
        from carry import LoadKey, LoadTrack
        tr = LoadTrack([LoadKey(0, (500, 800), 700, angle=0, yaw=0, lift=0),
                        LoadKey(2, (700, 760), 700, angle=-10, yaw=40, lift=1)])
        mid = tr.sample(1.0)
        self.assertAlmostEqual(mid.lift, 0.5, places=6)
        self.assertAlmostEqual(mid.yaw, 20.0, places=6)
        self.assertEqual(tr.sample(-5).lift, 0)
        self.assertEqual(tr.sample(99).lift, 1)

    def test_transfer_weights(self):
        from carry import Transfer
        tr = Transfer("grip_left", "amin", "souad", t0=10, t1=12)
        self.assertEqual(tr.weights(9), {"amin": 1.0, "souad": 0.0})
        w = tr.weights(11)
        self.assertAlmostEqual(w["amin"] + w["souad"], 1.0)
        self.assertEqual(tr.weights(13), {"amin": 0.0, "souad": 1.0})

    def test_prestage_general_crate(self):
        from carry import Carrier, prestage_general
        from prop_kit import anchors_from_3d, box_anchors3d
        fn = lambda base, w, a, y: anchors_from_3d(box_anchors3d(), base, w, a, y)
        carriers = [Carrier("souad", "grip_left", 430, 900, inward=1),
                    Carrier("taher", "grip_right", 470, 900, inward=-1)]
        base, angle, anchors, feasible = prestage_general(
            fn, (960, 880), 640, 0, 15, carriers, lift=1.0)
        self.assertTrue(feasible)
        for c in carriers:
            gy = anchors[c.anchor][1]
            self.assertLessEqual(gy, 900 - 0.10 * c.h)
            self.assertGreaterEqual(gy, 900 - 0.55 * c.h)

    def test_secondary_settle(self):
        from carry import secondary_settle
        self.assertEqual(secondary_settle(1.0, 2.0), 0.0)
        self.assertLess(abs(secondary_settle(6.0, 2.0)), 0.01)


class TestStagingEnvExecution(unittest.TestCase):
    def test_native_formats_not_crops(self):
        from staging import caption_safe, format_size, insert_plan
        self.assertEqual(format_size("H"), (1920, 1080))
        self.assertEqual(format_size("V"), (1080, 1920))
        plan = insert_plan("V", (0.5, 0.4), scale=2.0)
        self.assertTrue(plan["native"])
        self.assertLess(caption_safe("H")[1], 1080)

    def test_plate_jobs_require_native_camera(self):
        from env_kit import plate_jobs
        jobs = plate_jobs({"scene": "stair", "preset": "stair",
                           "cameras": [{"name": "stair_H", "format": "H"},
                                       {"name": "stair_V", "format": "V"}]})
        self.assertEqual([j["size"] for j in jobs], [[1920, 1080], [1080, 1920]])
        with self.assertRaises(ValueError):
            plate_jobs({"scene": "x", "cameras": [{"name": "c", "format": "crop"}]})

    def test_chunk_plan_absolute_clock(self):
        from execution import cache_key, chunk_plan
        plan = chunk_plan(4416, 504)
        self.assertEqual(sum(c["frames"] for c in plan), 4416)
        self.assertEqual(plan[1]["t_start"], 504 / 24)
        self.assertEqual(cache_key("sofa", yaw=10.01), cache_key("sofa", yaw=10.04))


def _has_cast():
    import config
    if not (os.environ.get("HOUMA_ASSETS") or os.environ.get("HOUMA_SOURCE")):
        return False
    try:
        config.cast_root()
        return True
    except FileNotFoundError:
        return False

@unittest.skipUnless(_has_cast(), "authorized HOUMA_ASSETS cast unavailable")
class TestCastGated(unittest.TestCase):
    def test_carry_group_different_carriers_and_prop(self):
        """Souad+Taher carry a crate (not Amin/Hassan sofa): residuals
        reported, grips attained within a few px."""
        from PIL import Image
        import performance as P
        from character_faces import mount
        from character_look import install
        mount(P); install(P, "cafe")
        from carry import Carrier, carry_group, prestage_general
        from prop_kit import anchors_from_3d, box_anchors3d, draw_box_prop
        fn = lambda base, w, a, y: anchors_from_3d(box_anchors3d(), base, w, a, y)
        carriers = [Carrier("souad", "grip_left", 430, 920, inward=1),
                    Carrier("taher", "grip_right", 470, 920, inward=-1)]
        base, angle, anchors, feasible = prestage_general(
            fn, (960, 900), 640, -4, 18, carriers, lift=1.0)
        self.assertTrue(feasible)
        blocks = carry_group(anchors, carriers, t=3.0, lift=1.0,
                             effort=0.8, travel=120)
        frame = Image.new("RGBA", (1920, 1080), (240, 230, 210, 255))
        from p3_acting import composite_block
        from cinema2 import CinemaFrame
        cinema = CinemaFrame(Image.new("RGBA", (1920, 1080),
                                       (240, 230, 210, 255)), preset="cafe")
        frame = cinema.start()
        results = [composite_block(frame, cinema, b) for b in blocks]
        draw_box_prop(frame, base, 640, angle=angle, yaw=18)
        for r in results:
            r["restamp"]("right")
            self.assertLess(r["grip_error"], 6.0)


if __name__ == "__main__":
    unittest.main()
