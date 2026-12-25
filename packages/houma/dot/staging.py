"""Native-format staging, inserts and thumbnail checks
(Free Delivery generalization, playbook §6-§7).

H 1920x1080 and V 1080x1920 are separate native cameras/layouts, never
crops of each other. This module plans and checks; it does not invent a
shot. A frame + filters is not a thumbnail: covers are pose-specific
illustration, checked here only for small-size readability.
"""
from __future__ import annotations

FORMATS = {"H": (1920, 1080), "V": (1080, 1920)}


def format_size(fmt):
    if fmt not in FORMATS:
        raise ValueError(f"unknown format {fmt!r}; expected H or V")
    return FORMATS[fmt]


def actor_height_px(plate_h, fraction):
    """Drawn standing height from a plate-relative fraction (director3
    used 0.48 of H height / 0.235 of V height for the same cast)."""
    return plate_h * fraction


def caption_safe(fmt):
    """Caption band (x0, y0, x1, y1) px: bottom strip, 6% side margins.
    Keep faces/grips/reveals out of it; RTL text drawn after camera move."""
    w, h = format_size(fmt)
    band = 132 if fmt == "V" else 90
    return (round(w * 0.06), h - band - 62, round(w * 0.94), h - band + 62)


def insert_plan(fmt, focus_uv, scale=2.0):
    """Plan a native insert/close-up around a focus point (normalized
    top-left UV on the native plate). Returns the plate region to stage
    at native resolution -- the insert is re-staged/re-drawn, not a
    digital zoom of the wide master."""
    w, h = format_size(fmt)
    if scale < 1:
        raise ValueError("insert scale must be >= 1")
    rw, rh = w / scale, h / scale
    x0 = min(max(focus_uv[0] * w - rw / 2, 0), w - rw)
    y0 = min(max(focus_uv[1] * h - rh / 2, 0), h - rh)
    return {"format": fmt, "region_px": (round(x0), round(y0),
                                         round(x0 + rw), round(y0 + rh)),
            "scale": scale, "native": True}


def apply_aperture(layer_rgba, aperture_mask):
    """Multiply a behind-wall layer's alpha by an aperture matte
    (white = visible behind arch). Foreground stays unmasked; apply
    only to the portion behind the wall, during crossing."""
    import numpy as np
    from PIL import Image
    a = np.asarray(layer_rgba).astype(np.float32)
    m = np.asarray(aperture_mask.resize(layer_rgba.size)).astype(np.float32) / 255.0
    a[..., 3] *= m
    return Image.fromarray(a.astype("uint8"), "RGBA")


def thumbnail_check(image, widths=(320, 160)):
    """Small-size readability metrics for a cover candidate: mean
    contrast and edge energy at mobile widths, colour and mono.
    A check, not an artistic verdict -- faces/silhouette/one hook are
    judged by eye (playbook §7)."""
    import numpy as np
    out = {}
    for w in widths:
        h = max(1, round(image.height * w / image.width))
        small = image.convert("RGB").resize((w, h))
        arr = np.asarray(small).astype(np.float32)
        gray = arr.mean(axis=2)
        gx = np.abs(np.diff(gray, axis=1)).mean()
        gy = np.abs(np.diff(gray, axis=0)).mean()
        out[str(w)] = {
            "size": [w, h],
            "contrast_std": round(float(gray.std()), 2),
            "edge_energy": round(float(gx + gy), 2),
            "mono_contrast_std": round(float(
                np.asarray(small.convert("L")).astype(np.float32).std()), 2),
        }
    return out


def layer_order(behind_wall, load, carriers_front):
    """Depth contract for a yawing load crossing a threshold: draw
    behind-wall layer (aperture-masked) -> load -> near carrier
    foreground restamp -> grasping hands. Returns the ordered names."""
    return [behind_wall, load, carriers_front, "grasping_hands"]
