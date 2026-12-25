"""Parametric prop kit: new furniture / boxes / doors / carts without
re-authoring a mesh first (Free Delivery generalization, playbook §5).

Two tiers, same anchor contract (base = front foot-line centre, width =
nominal front width, +angle clockwise on screen, +yaw right end toward
camera, depressed-orthographic projection shared with ``p3_props``):

1. ``register_kind(name, anchors3d)`` adds a kind to ``p3_props.KEYS`` so
   ``anchors3``/``draw3`` machinery (and the C rasterizer, once geometry
   exists in ``p3_props_geometry.objects``) can use it. Anchors alone do
   not draw: drawing needs geometry or tier 2.
2. ``draw_box_prop`` draws a shaded projected cuboid (crate, wardrobe,
   table block, cart body) with PIL polygons and returns the same anchor
   dict, so acting code is identical before/after a hero mesh replaces it.
   This is a staging/proof tier, not a claim of hero finish.

Doors are hinge props: ``door_anchors`` rotates the free edge about the
hinge socket; the handle anchor is what a hand solves to. Never infer
handles from alpha/box extrema.
"""
from __future__ import annotations

import math

# Same camera constants as p3_props_geometry (18-degree depressed ortho).
F = float(math.cos(math.radians(18)))
E = float(math.sin(math.radians(18)))


def project3(point, yaw=0.0):
    x, d, z = point
    t = math.radians(float(yaw)); c, s = math.cos(t), math.sin(t)
    return (x * c + d * s, -F * z - E * (-x * s + d * c))


def _rolled(point, base, width, angle):
    x, y = point
    r = math.radians(angle); c, s = math.cos(r), math.sin(r)
    return (float(base[0] + width * (c * x - s * y)),
            float(base[1] + width * (s * x + c * y)))


def anchors_from_3d(anchors3d, base_xy, width, angle=0.0, yaw=0.0):
    return {n: _rolled(project3(p, yaw), base_xy, width, angle)
            for n, p in anchors3d.items()}


def box_anchors3d(depth=0.32, height=0.42, grip_z=0.10):
    """Crate/wardrobe/table block in width units (x right, y back, z up)."""
    hx, dy = 0.5, depth
    return {
        "base": (0, 0, 0),
        "grip_left": (-hx + 0.03, 0.0, grip_z),
        "grip_right": (hx - 0.03, 0.0, grip_z),
        "handle_left": (-hx + 0.03, 0.0, grip_z),
        "handle_right": (hx - 0.03, 0.0, grip_z),
        "foot_left": (-hx + 0.02, 0.0, 0.0),
        "foot_right": (hx - 0.02, 0.0, 0.0),
        "foot_back_left": (-hx + 0.02, dy, 0.0),
        "foot_back_right": (hx - 0.02, dy, 0.0),
        "top_center": (0, dy / 2, height),
        "deck": (0, dy / 2, height),
        "seat": (0, dy / 2, height),
    }


def register_kind(name, anchors3d):
    """Register anchors with p3_props so anchors3() resolves the kind.
    Returns the kind name. Drawing still needs geometry (see module doc)."""
    import p3_props
    p3_props.KEYS[name] = dict(anchors3d)
    return name


def draw_box_prop(frame, base_xy, width, angle=0.0, yaw=0.0, depth=0.32,
                  height=0.42, grip_z=0.10, colors=((150, 96, 58),
                  (176, 118, 72), (122, 76, 44)), outline=(70, 44, 26)):
    """Draw a shaded cuboid; return projected anchors (same contract)."""
    from PIL import ImageDraw
    hx, dy, hz = 0.5, depth, height
    corners = {
        "flb": (-hx, 0, 0), "frb": (hx, 0, 0),
        "blb": (-hx, dy, 0), "brb": (hx, dy, 0),
        "flt": (-hx, 0, hz), "frt": (hx, 0, hz),
        "blt": (-hx, dy, hz), "brt": (hx, dy, hz),
    }
    px = {k: _rolled(project3(v, yaw), base_xy, width, angle)
          for k, v in corners.items()}
    # Painter order by mean depth (y back = farther under this camera).
    faces = [
        (("blb", "brb", "brt", "blt"), colors[2]),   # back
        (("flb", "blb", "blt", "flt"), colors[2]),   # left
        (("frb", "brb", "brt", "frt"), colors[0]),   # right
        (("flt", "frt", "brt", "blt"), colors[1]),   # top
        (("flb", "frb", "frt", "flt"), colors[0]),   # front
    ]
    d = ImageDraw.Draw(frame, "RGBA")
    for names, col in faces:
        d.polygon([px[n] for n in names], fill=col + (255,),
                  outline=outline + (255,), width=max(1, round(width / 300)))
    return anchors_from_3d(box_anchors3d(depth, height, grip_z),
                           base_xy, width, angle, yaw)


def door_anchors(hinge_xy, width, height, swing_deg=0.0, angle=0.0):
    """Hinged door in screen space. ``swing_deg`` 0 = closed (door spans
    +x from hinge), 90 = edge-on toward camera (foreshortened, handle
    drops toward viewer). Returns hinge/handle/free-edge sockets."""
    s = math.radians(swing_deg)
    span = width * math.cos(s)
    drop = width * math.sin(s) * E  # toward-camera edge reads lower
    local = {
        "hinge_bottom": (0.0, 0.0),
        "hinge_top": (0.0, -height),
        "handle": (span * 0.92, -height * 0.52 + drop * 0.92),
        "grip": (span * 0.92, -height * 0.52 + drop * 0.92),
        "free_bottom": (span, drop),
        "free_top": (span, -height + drop),
        "socket": (span * 0.92, -height * 0.52 + drop * 0.92),
    }
    return {n: _rolled((x / width, y / width), hinge_xy, width, angle)
            for n, (x, y) in local.items()}


def cart_anchors(base_xy, width, angle=0.0, yaw=0.0):
    """Delivery cart = dolly anchors from p3_props (deck socket carries
    the load; grips steer). Thin wrapper so callers name the intent."""
    from p3_props import anchors3
    return anchors3("dolly", base_xy, width, angle, yaw)
