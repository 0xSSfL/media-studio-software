"""Tests for grip attachment, secondary motion and painted prop anchors.
Run: python3 -m pytest test_grip_motion.py  (or plain python3)."""
import math
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dot"))

from PIL import Image

import barber_props as B
from grip_motion import Spring, Track, paste_at_grip, spin_state


def test_paste_at_grip_anchor_is_exact_under_rotation():
    # a prop with a single red pixel at its grip anchor must land that
    # pixel on the palm at any rotation -- the anti-detached-mitt property
    prop = Image.new("RGBA", (80, 40), (0, 0, 0, 0))
    prop.putpixel((20, 20), (255, 0, 0, 255))
    for angle in (0, 37, 180, 216, -95):
        frame = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
        anchor = paste_at_grip(frame, prop, (20, 20), (150, 140), angle)
        assert anchor == (150.0, 140.0)
        px = [frame.getpixel((150 + dx, 140 + dy))
              for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
        assert max(p[0] for p in px) > 200, angle


def test_spring_lags_then_settles():
    s = Spring(stiffness=70, damping=8.5)
    vals = [s.step(40.0) for _ in range(24)]  # 1 s at 24 fps
    assert vals[0] < 8.0            # lag: not there instantly (no snap)
    assert max(vals) > 40.0          # overshoot: cloth-like secondary
    for _ in range(72):
        v = s.step(40.0)
    assert abs(v - 40.0) < 0.5       # settles on target


def test_track_endpoints_and_midpoint():
    tr = Track([(0.0, (0.0, 10.0)), (2.0, (100.0, 30.0))])
    assert tr(-1) == (0.0, 10.0) and tr(5) == (100.0, 30.0)
    assert tr(1.0) == (50.0, 20.0)
    # every 1/24 s sample differs: 24 fps motion, not on-twos holds
    samples = [tr(i / 24)[0] for i in range(49)]
    assert all(b > a for a, b in zip(samples, samples[1:]))


def test_spin_never_flattens_face():
    for i in range(97):
        squash, flip, orbit, depth = spin_state(i / 96)
        assert squash >= 0.55
        assert 0.879 <= depth <= 1.001
    assert spin_state(0.25)[1] is False and spin_state(0.5)[1] is True


def test_prop_anchors_inside_canvas_and_grip_has_paint():
    makers = [lambda: B.make_scissors(150, 16), lambda: B.make_spray(170),
              lambda: B.make_comb(140), lambda: B.make_ticket(120)]
    for make in makers:
        img, grip, _ = make()
        assert 0 <= grip[0] < img.width and 0 <= grip[1] < img.height
        # paint exists at/near the grip so the hand visibly wraps material
        gx, gy = round(grip[0]), round(grip[1])
        near = [img.getpixel((min(img.width - 1, max(0, gx + dx)),
                              min(img.height - 1, max(0, gy + dy))))[3]
                for dx in range(-6, 7, 3) for dy in range(-6, 7, 3)]
        assert max(near) > 200


def test_scissors_snip_moves_blades():
    open_img, _, _ = B.make_scissors(160, 18)
    shut_img, _, _ = B.make_scissors(160, 1.5)
    assert open_img.tobytes() != shut_img.tobytes()
    # open blades cover more vertical extent at the tip half
    def tip_span(img):
        a = img.split()[3]
        cols = [a.crop((img.width // 2, y, img.width, y + 1)).getbbox()
                for y in range(img.height)]
        rows = [y for y, c in enumerate(cols) if c]
        return max(rows) - min(rows)
    assert tip_span(open_img) > tip_span(shut_img) + 10


def test_spray_squeeze_moves_trigger():
    a, _, _ = B.make_spray(170, 0.0)
    b, _, _ = B.make_spray(170, 1.0)
    assert a.tobytes() != b.tobytes()


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("all tests passed")


class TestGripMotion(unittest.TestCase):
    def test_paste_at_grip_anchor_is_exact_under_rotation(self): test_paste_at_grip_anchor_is_exact_under_rotation()
    def test_spring_lags_then_settles(self): test_spring_lags_then_settles()
    def test_track_endpoints_and_midpoint(self): test_track_endpoints_and_midpoint()
    def test_spin_never_flattens_face(self): test_spin_never_flattens_face()
    def test_prop_anchors_inside_canvas_and_grip_has_paint(self): test_prop_anchors_inside_canvas_and_grip_has_paint()
    def test_scissors_snip_moves_blades(self): test_scissors_snip_moves_blades()
    def test_spray_squeeze_moves_trigger(self): test_spray_squeeze_moves_trigger()


class TestNeutralCape(unittest.TestCase):
    def test_white_cape_is_default(self):
        from PIL import Image
        import barber_props as B
        frame=Image.new("RGBA",(500,500),(0,0,0,0))
        B.draw_cape(frame,(250,60),300,320)
        region=[frame.getpixel((x,y)) for x in range(180,321,20) for y in range(200,361,20)]
        bright=max(region,key=lambda px: px[0]+px[1]+px[2])
        self.assertGreater(bright[0],200)
        self.assertGreater(bright[2],160)
