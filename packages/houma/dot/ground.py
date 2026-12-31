"""Generalized support geometry for Houma acting (Free Delivery generalization).

Rule (playbook §4): geometry -> prop anchors -> feasible actor targets ->
solved endpoints -> compositing. A support is a discrete physical surface
(tread, landing, curb, doorstep, cart deck); the pelvis may interpolate
smoothly (``body_y``) but a planted sole must sit on a real support
(``contact``). Authored curves, not physics simulation.

Pure math: no cast, no assets. ``StairGround`` is re-exported from
``p3_acting`` when available so episode code keeps one implementation;
``SupportGround`` below is the asset-free equivalent for new sets and tests.
"""
from __future__ import annotations

import math
from bisect import bisect_right


def _cl(x, a=0.0, b=1.0):
    return max(a, min(b, float(x)))


def _mix(a, b, u):
    return a + (b - a) * u


class FlatGround:
    """One horizontal support plane at screen y (px, +y down)."""

    def __init__(self, y):
        self.y = float(y)

    def contact(self, x):
        return float(x), self.y

    def body_y(self, x):
        return self.y

    __call__ = body_y


class SupportGround:
    """Discrete supports from projected segments, e.g. stair treads.

    ``supports``: iterable of ((x0, y0), (x1, y1)) screen-px segments
    (front edge of each tread/landing, already projected from the real
    camera). ``anchors``: optional (x, y) walking-line points for smooth
    pelvis height; derived from segment midpoints when omitted.
    """

    def __init__(self, supports, anchors=None, inset=0.08):
        segs = []
        for a, b in supports:
            a = (float(a[0]), float(a[1])); b = (float(b[0]), float(b[1]))
            if b[0] < a[0]:
                a, b = b, a
            if b[0] - a[0] < 0.001:
                continue
            f = min(float(inset), 3.0 / max(0.01, b[0] - a[0]))
            segs.append(((_mix(a[0], b[0], f), _mix(a[1], b[1], f)),
                         (_mix(b[0], a[0], f), _mix(b[1], a[1], f))))
        if not segs:
            raise ValueError("no actual support segments")
        self.supports = sorted(segs, key=lambda s: s[0][0])
        pts = anchors or [((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)
                          for a, b in self.supports]
        self.points = sorted((float(x), float(y)) for x, y in pts)
        self.xs = [p[0] for p in self.points]

    @classmethod
    def from_camera_meta(cls, meta, width, height, inset=0.08):
        """Build from exported anchor JSON: supports[].front_uv (normalized
        top-left UV, native plate, before any camera push). Never reuse H
        coordinates on a V plate."""
        supports = []
        for row in meta.get("supports", []):
            pair = row.get("front_uv") if isinstance(row, dict) else row
            if pair and len(pair) == 2:
                supports.append(tuple((q[0] * width, q[1] * height) for q in pair))
        anchors = [(s["uv"][0] * width, s["uv"][1] * height)
                   for s in meta.get("steps", []) if isinstance(s, dict) and "uv" in s]
        return cls(supports, anchors=anchors or None, inset=inset)

    @classmethod
    def stairs(cls, x0, y0, tread_px, riser_px, steps, direction=1):
        """Synthetic projected stair for proofs/tests (not a plate substitute
        in production: real sets export supports from Blender)."""
        d = 1 if direction >= 0 else -1
        supports = []
        for i in range(steps):
            xa = x0 + d * i * tread_px
            xb = x0 + d * (i + 1) * tread_px
            y = y0 - i * riser_px
            supports.append(((xa, y), (xb, y)))
        return cls(supports)

    def contact(self, x):
        a, b = min(self.supports, key=lambda p: max(p[0][0] - x, x - p[1][0], 0.0))
        q = _cl(x, a[0], b[0])
        return q, _mix(a[1], b[1], _cl((q - a[0]) / max(1e-5, b[0] - a[0])))

    def body_y(self, x):
        i = bisect_right(self.xs, x)
        if i <= 0:
            return self.points[0][1]
        if i >= len(self.points):
            return self.points[-1][1]
        a, b = self.points[i - 1], self.points[i]
        return _mix(a[1], b[1], _cl((x - a[0]) / max(1e-5, b[0] - a[0])))

    __call__ = body_y

    def pitch_px(self):
        pitches = [b - a for a, b in zip(self.xs, self.xs[1:]) if b - a > 1]
        return min(pitches) if pitches else math.inf


def ground_y(ground, x):
    """Smooth pelvis height for a float / callable / ground object."""
    if hasattr(ground, "body_y"):
        return float(ground.body_y(x))
    return float(ground(x) if callable(ground) else ground)


def contact_xy(ground, x):
    """Discrete sole contact for a float / callable / ground object."""
    if hasattr(ground, "contact"):
        q = ground.contact(x)
        return float(q[0]), float(q[1])
    return float(x), ground_y(ground, x)


try:  # one implementation in episode code; asset-free fallback above
    from p3_acting import StairGround  # noqa: F401
except Exception:  # cast/assets absent: SupportGround covers the contract
    StairGround = SupportGround
