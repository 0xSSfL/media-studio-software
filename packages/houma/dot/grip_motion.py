"""Grip attachment + secondary-motion primitives for Houma character work.

Fixes the C2 defect class directly:
* Props are pasted by their *grip anchor* onto the actor's *actual* reachable
  palm (``draw_actor(...)['grips'][side]``), then the hand is restamped over
  the handle. The prop can therefore never float detached from the hand, and
  the forearm drawn by the IK rig stays visible and connected.
* Secondary motion (cape hem, hijab tail, head lag) is a damped spring
  integrated once per rendered frame at 24 fps -- real per-frame motion,
  not 12 Hz on-twos holds.

Stdlib + Pillow only. Deterministic: no wall clock, no unseeded randomness.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, x))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(t: float) -> float:
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def ease_out_back(t: float, s: float = 1.70158) -> float:
    t = clamp(t)
    return 1.0 + (s + 1.0) * (t - 1.0) ** 3 + s * (t - 1.0) ** 2


class Track:
    """Keyframe track with smoothstep interpolation between keys.

    Keys are (time_seconds, value); values may be scalars or (x, y) tuples.
    Outside the key range the end values hold. Sampling is a pure function
    of time, so every 1/24 s frame gets its own pose.
    """

    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k[0])
        if not self.keys:
            raise ValueError("Track needs at least one key")

    def __call__(self, t: float):
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        if t >= ks[-1][0]:
            return ks[-1][1]
        for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
            if t0 <= t <= t1:
                u = smoothstep((t - t0) / max(1e-9, t1 - t0))
                if isinstance(v0, tuple):
                    return tuple(lerp(a, b, u) for a, b in zip(v0, v1))
                return lerp(v0, v1, u)
        return ks[-1][1]  # pragma: no cover


@dataclass
class Spring:
    """Damped spring chasing a moving target (secondary motion lag).

    Semi-implicit Euler at the render dt. ``stiffness``/``damping`` are
    tuned per material: cape hem soft, hijab tail softer, head lag stiff.
    """

    value: float = 0.0
    velocity: float = 0.0
    stiffness: float = 90.0
    damping: float = 11.0

    def step(self, target: float, dt: float = 1.0 / 24.0) -> float:
        accel = self.stiffness * (target - self.value) - self.damping * self.velocity
        self.velocity += accel * dt
        self.value += self.velocity * dt
        return self.value


def paste_at_grip(frame, prop_img, grip_xy, palm_xy, angle_deg: float = 0.0):
    """Paste ``prop_img`` so its grip anchor lands exactly on ``palm_xy``.

    ``angle_deg`` rotates clockwise on screen around the grip anchor
    (matching performance.py's rotation convention). Rotation is done on a
    canvas centred on the anchor, so the anchor itself never drifts --
    the C2 'detached mitt' failure (hand art near, but not on, the prop)
    is impossible by construction. Returns the anchor screen position.
    """
    from PIL import Image

    gx, gy = grip_xy
    w, h = prop_img.size
    side = int(math.ceil(2 * max(gx, gy, w - gx, h - gy))) + 4
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.alpha_composite(prop_img, (round(side / 2 - gx), round(side / 2 - gy)))
    if angle_deg:
        # PIL rotate() is counter-clockwise; negate for screen-clockwise.
        canvas = canvas.rotate(-angle_deg, resample=Image.Resampling.BICUBIC)
    frame.alpha_composite(
        canvas, (round(palm_xy[0] - side / 2), round(palm_xy[1] - side / 2))
    )
    return (float(palm_xy[0]), float(palm_xy[1]))


def attach_prop(frame, actor_result, side, prop_img, grip_xy, angle_deg=0.0):
    """Attach a prop to an actor's actual palm and restamp the hand over it.

    ``actor_result`` is the dict returned by performance.draw_actor.
    Returns (anchor_xy, reach_error_px) where reach error is measured by
    the caller against its requested target; the anchor itself is exact.
    """
    palm = actor_result["grips"][side]
    anchor = paste_at_grip(frame, prop_img, grip_xy, palm, angle_deg)
    actor_result["restamp"](frame, side)  # fingers wrap over the handle
    return anchor


def spin_state(phase: float):
    """Barber-chair spin around the vertical axis, phase in turns (0..1).

    Returns (squash, flip, orbit_x, depth): horizontal squash never drops
    below 0.55 so the face stays readable through the turn (a full
    cos() squash flattens the head to a sliver -- the dishonest-motion
    failure), flip marks the back half of the turn, orbit_x/depth give
    the elliptical path of a chair rotating in place.
    """
    a = 2.0 * math.pi * phase
    c, s = math.cos(a), math.sin(a)
    return (0.55 + 0.45 * abs(c), c < 0, s, 0.94 + 0.06 * c)
