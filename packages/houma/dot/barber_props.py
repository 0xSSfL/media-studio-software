"""Painted barber props for Houma «الطابور ديال الحلاق» (the barber queue).

Same art language as dot/props2.py and character_look.py: warm ink outline
(#3d2119, the cast ink), two-light shading (warm key upper-left, cool rim),
paper grain, supersampled vector shapes -- not flat placeholders. Every
hand prop publishes a grip anchor in its own pixel space; attach it with
grip_motion.attach_prop so the hand wraps the handle.

Design space is authored at SS=3 supersampling and downscaled once.
Anchors in props.json are normalised (0..1) so they survive rescaling.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 3
INK = (61, 33, 26, 255)


def _canvas(w, h):
    return Image.new("RGBA", (round(w * SS), round(h * SS)), (0, 0, 0, 0))


def _finish(im, w, h):
    return im.resize((round(w), round(h)), Image.Resampling.LANCZOS)


def _grain(im, seed, strength=7):
    """Paper grain clipped to existing alpha (character_look language)."""
    a = np.asarray(im).astype(np.int16)
    rng = np.random.default_rng(seed)
    small = rng.normal(0, strength, (max(2, im.height // 9), max(2, im.width // 9)))
    noise = np.asarray(
        Image.fromarray(((small - small.min()) * 255 / max(1e-9, np.ptp(small))).astype("uint8"))
        .resize(im.size, Image.Resampling.BICUBIC), dtype=np.int16)
    noise = (noise - noise.mean()) * (strength / max(1.0, noise.std()))
    mask = a[:, :, 3] > 20
    for ch in range(3):
        a[:, :, ch] = np.where(mask, np.clip(a[:, :, ch] + noise, 0, 255), a[:, :, ch])
    return Image.fromarray(a.astype("uint8"))


def _vgrad_poly(size, pts, top, bottom):
    """Polygon filled with a vertical two-light gradient."""
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).polygon([(x * SS, y * SS) for x, y in pts], fill=255)
    grad = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    t = np.linspace(0, 1, size[1])[:, None]
    for ch in range(4):
        grad[:, :, ch] = (top[ch] * (1 - t) + bottom[ch] * t).astype(np.uint8)
    grad[:, :, 3] = np.asarray(mask)
    return Image.fromarray(grad)


def _poly(d, pts, fill, outline=INK, width=2.2):
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill)
    if outline:
        d.line([(x * SS, y * SS) for x, y in pts] + [(pts[0][0] * SS, pts[0][1] * SS)],
               fill=outline, width=round(width * SS), joint="curve")


def _line(d, pts, fill, width=2.0):
    d.line([(x * SS, y * SS) for x, y in pts], fill=fill,
           width=max(1, round(width * SS)), joint="curve")


def _ell(d, box, fill, outline=INK, width=2.2):
    d.ellipse([v * SS for v in box], fill=fill, outline=outline,
              width=max(1, round(width * SS)))


# ---------------------------------------------------------------- scissors
def make_scissors(length=150, open_deg=16):
    """Barber scissors, blades pointing +x, grip anchor between the rings.

    Returns (image, grip_xy, tip_xy) in final pixel space. ``open_deg`` is
    the half-angle of each blade; animating it 16 -> 1 deg is the snip.
    """
    w, h = length, length * 0.62
    im = _canvas(w, h)
    d = ImageDraw.Draw(im)
    pivot = (w * 0.42, h * 0.50)
    grip = (w * 0.16, h * 0.50)
    for sign, shade in ((1, (196, 205, 208, 255)), (-1, (150, 163, 168, 255))):
        a = math.radians(open_deg * sign)
        tip = (pivot[0] + math.cos(a) * w * 0.56, pivot[1] + math.sin(a) * w * 0.56)
        perp = (-math.sin(a), math.cos(a))
        bw = w * 0.045
        blade = [(pivot[0] + perp[0] * bw, pivot[1] + perp[1] * bw),
                 (tip[0] - math.cos(a) * w * 0.05 + perp[0] * bw * 0.25,
                  tip[1] - math.sin(a) * w * 0.05 + perp[1] * bw * 0.25),
                 tip,
                 (pivot[0] - perp[0] * bw * 0.7, pivot[1] - perp[1] * bw * 0.7)]
        im.alpha_composite(_vgrad_poly(im.size, blade, (232, 238, 238, 255), shade))
        d = ImageDraw.Draw(im)
        _poly(d, blade, None, INK, 1.8)
        # bright cutting edge
        _line(d, [blade[3], tip], (245, 248, 246, 255), 1.4)
        # shank from pivot down to finger ring
        ring_c = (w * 0.13, h * 0.50 + sign * h * 0.24)
        _line(d, [pivot, (w * 0.24, h * 0.50 + sign * h * 0.17), ring_c],
              (120, 132, 138, 255), w * 0.055)
        _line(d, [pivot, (w * 0.24, h * 0.50 + sign * h * 0.17), ring_c],
              (205, 214, 216, 255), w * 0.030)
        # finger ring: thick ink-edged metal ellipse with a real hole
        rx, ry = w * 0.105, h * 0.185
        _ell(d, (ring_c[0] - rx, ring_c[1] - ry, ring_c[0] + rx, ring_c[1] + ry),
             (168, 180, 184, 255), INK, 2.4)
        _ell(d, (ring_c[0] - rx * 0.55, ring_c[1] - ry * 0.55,
                 ring_c[0] + rx * 0.55, ring_c[1] + ry * 0.55),
             (0, 0, 0, 0), (90, 100, 104, 255), 1.6)
        # punch the hole back to transparent
        hole = Image.new("L", im.size, 0)
        ImageDraw.Draw(hole).ellipse(
            [(ring_c[0] - rx * 0.52) * SS, (ring_c[1] - ry * 0.52) * SS,
             (ring_c[0] + rx * 0.52) * SS, (ring_c[1] + ry * 0.52) * SS], fill=255)
        arr = np.asarray(im).copy()
        arr[:, :, 3] = np.where(np.asarray(hole) > 0, 0, arr[:, :, 3])
        im = Image.fromarray(arr)
        d = ImageDraw.Draw(im)
    # pivot screw with slot + warm glint
    r = w * 0.045
    _ell(d, (pivot[0] - r, pivot[1] - r, pivot[0] + r, pivot[1] + r),
         (214, 178, 106, 255), INK, 2.0)
    _line(d, [(pivot[0] - r * 0.6, pivot[1] + r * 0.3),
              (pivot[0] + r * 0.6, pivot[1] - r * 0.3)], INK, 1.8)
    _ell(d, (pivot[0] - r * 0.55, pivot[1] - r * 0.7,
             pivot[0] - r * 0.1, pivot[1] - r * 0.3), (255, 240, 200, 255), None)
    im = _grain(im, 11, 5)
    tip = (w * 0.98, h * 0.50)
    return _finish(im, w, h), grip, tip


# ---------------------------------------------------------------- spray
def make_spray(height=170, squeeze=0.0):
    """Trigger spray bottle, nozzle pointing -x, grip on the bottle neck.

    Returns (image, grip_xy, nozzle_xy). ``squeeze`` 0..1 pulls the trigger.
    """
    w, h = height * 0.62, height
    im = _canvas(w, h)
    d = ImageDraw.Draw(im)
    body = [(w * 0.30, h * 0.34), (w * 0.72, h * 0.34), (w * 0.80, h * 0.46),
            (w * 0.80, h * 0.90), (w * 0.72, h * 0.98), (w * 0.30, h * 0.98),
            (w * 0.22, h * 0.90), (w * 0.22, h * 0.46)]
    im.alpha_composite(_vgrad_poly(im.size, body, (168, 216, 205, 235),
                                   (52, 128, 128, 245)))
    d = ImageDraw.Draw(im)
    # liquid level + meniscus
    _poly(d, [(w * 0.24, h * 0.58), (w * 0.78, h * 0.58), (w * 0.78, h * 0.90),
              (w * 0.70, h * 0.96), (w * 0.32, h * 0.96), (w * 0.24, h * 0.90)],
          (38, 148, 152, 190), None)
    _line(d, [(w * 0.24, h * 0.58), (w * 0.51, h * 0.555), (w * 0.78, h * 0.58)],
          (210, 240, 232, 255), 2.0)
    # label with droplet mark + stripes (no fake text)
    _poly(d, [(w * 0.28, h * 0.64), (w * 0.74, h * 0.64), (w * 0.74, h * 0.86),
              (w * 0.28, h * 0.86)], (246, 232, 196, 255), INK, 1.8)
    _poly(d, [(w * 0.28, h * 0.64), (w * 0.74, h * 0.64), (w * 0.74, h * 0.70),
              (w * 0.28, h * 0.70)], (196, 64, 52, 255), None)
    cx, cy = w * 0.51, h * 0.775
    _poly(d, [(cx, cy - h * 0.045), (cx + w * 0.075, cy + h * 0.02),
              (cx + w * 0.05, cy + h * 0.055), (cx - w * 0.05, cy + h * 0.055),
              (cx - w * 0.075, cy + h * 0.02)], (52, 150, 160, 255), INK, 1.6)
    # glass highlight + cool rim
    _line(d, [(w * 0.30, h * 0.42), (w * 0.29, h * 0.88)], (240, 250, 244, 200), 3.2)
    _line(d, [(w * 0.76, h * 0.46), (w * 0.76, h * 0.88)], (24, 84, 92, 220), 2.6)
    _poly(d, body, None, INK, 2.4)
    # neck collar (the grip) with ridges
    _poly(d, [(w * 0.38, h * 0.24), (w * 0.64, h * 0.24), (w * 0.64, h * 0.36),
              (w * 0.38, h * 0.36)], (196, 64, 52, 255), INK, 2.2)
    for i in range(5):
        x = w * (0.42 + i * 0.05)
        _line(d, [(x, h * 0.255), (x, h * 0.345)], (140, 38, 32, 255), 1.6)
    # trigger head: barrel to nozzle (-x), trigger lever pulled by squeeze
    head = [(w * 0.06, h * 0.10), (w * 0.66, h * 0.06), (w * 0.70, h * 0.16),
            (w * 0.64, h * 0.26), (w * 0.40, h * 0.26), (w * 0.34, h * 0.18),
            (w * 0.10, h * 0.18)]
    im.alpha_composite(_vgrad_poly(im.size, head, (238, 110, 88, 255),
                                   (168, 48, 40, 255)))
    d = ImageDraw.Draw(im)
    _poly(d, head, None, INK, 2.4)
    _ell(d, (w * 0.015, h * 0.095, w * 0.11, h * 0.185), (70, 60, 58, 255), INK, 2.0)
    pull = squeeze * w * 0.10
    trig = [(w * 0.36, h * 0.20), (w * 0.16 + pull, h * 0.34),
            (w * 0.20 + pull, h * 0.42), (w * 0.40, h * 0.30)]
    _poly(d, trig, (222, 84, 66, 255), INK, 2.2)
    _line(d, [(w * 0.14, h * 0.09), (w * 0.60, h * 0.065)], (255, 214, 190, 255), 2.2)
    im = _grain(im, 23, 6)
    grip = (w * 0.51, h * 0.40)
    nozzle = (w * 0.03, h * 0.14)
    return _finish(im, w, h), grip, nozzle


# ---------------------------------------------------------------- comb
def make_comb(length=140):
    """Tortoiseshell barber comb, teeth down, grip at the spine tail (+x end).

    Returns (image, grip_xy, teeth_xy)."""
    w, h = length, length * 0.34
    im = _canvas(w, h)
    d = ImageDraw.Draw(im)
    spine = [(w * 0.02, h * 0.10), (w * 0.86, h * 0.04), (w * 0.99, h * 0.16),
             (w * 0.99, h * 0.42), (w * 0.86, h * 0.50), (w * 0.02, h * 0.52)]
    im.alpha_composite(_vgrad_poly(im.size, spine, (196, 120, 58, 255),
                                   (110, 56, 30, 255)))
    d = ImageDraw.Draw(im)
    rng = random.Random(7)
    for _ in range(26):  # tortoiseshell mottling
        x, y = rng.uniform(0.05, 0.95) * w, rng.uniform(0.12, 0.44) * h
        r = rng.uniform(0.012, 0.032) * w
        _ell(d, (x - r, y - r * 0.5, x + r, y + r * 0.5),
             (70, 34, 18, 75), None)
    _poly(d, spine, None, INK, 2.2)
    n = 17
    for i in range(n):
        x = w * (0.05 + 0.80 * i / (n - 1))
        long_tooth = i in (0, n - 1)
        tip_y = h * (0.99 if long_tooth else 0.90 - 0.10 * abs(i - n / 2) / (n / 2))
        tw = w * 0.016
        tooth = [(x - tw, h * 0.46), (x + tw, h * 0.46),
                 (x + tw * 0.45, tip_y), (x - tw * 0.45, tip_y)]
        _poly(d, tooth, (150, 82, 40, 255), INK, 1.3)
        _line(d, [(x - tw * 0.4, h * 0.50), (x - tw * 0.2, tip_y - h * 0.06)],
              (232, 170, 104, 255), 1.1)
    _line(d, [(w * 0.05, h * 0.16), (w * 0.90, h * 0.10)], (246, 196, 130, 255), 2.4)
    im = _grain(im, 31, 6)
    return _finish(im, w, h), (w * 0.93, h * 0.28), (w * 0.45, h * 0.92)


# ---------------------------------------------------------------- ticket
def _font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(p, round(size * SS))
        except OSError:
            continue
    return ImageFont.load_default()


def make_ticket(width=120, number="07"):
    """Queue ticket, grip at bottom-centre edge (pinched between fingers).

    Returns (image, grip_xy, centre_xy)."""
    w, h = width, width * 0.62
    im = _canvas(w, h)
    d = ImageDraw.Draw(im)
    body = [(w * 0.03, h * 0.06), (w * 0.97, h * 0.06), (w * 0.97, h * 0.94),
            (w * 0.03, h * 0.94)]
    im.alpha_composite(_vgrad_poly(im.size, body, (250, 240, 214, 255),
                                   (232, 210, 168, 255)))
    d = ImageDraw.Draw(im)
    _poly(d, [(w * 0.03, h * 0.06), (w * 0.97, h * 0.06), (w * 0.97, h * 0.30),
              (w * 0.03, h * 0.30)], (36, 110, 112, 255), None)
    # barber-pole mini stripes on the header
    for i in range(7):
        x = w * (0.06 + i * 0.135)
        _poly(d, [(x, h * 0.30), (x + w * 0.05, h * 0.06), (x + w * 0.10, h * 0.06),
                  (x + w * 0.05, h * 0.30)], (246, 232, 196, 255), None)
    _poly(d, body, None, INK, 2.4)
    f = _font(h * 0.44)
    d.text((w * 0.5 * SS, h * 0.63 * SS), number, font=f, fill=(150, 44, 36, 255),
           anchor="mm", stroke_width=round(0.8 * SS), stroke_fill=INK)
    # perforation: dashed line + punched holes on both short edges
    for i in range(9):
        x = w * (0.10 + i * 0.10)
        _line(d, [(x, h * 0.36), (x + w * 0.045, h * 0.36)], (150, 120, 84, 255), 1.6)
    arr = np.asarray(im).copy()
    hole = Image.new("L", im.size, 0)
    hd = ImageDraw.Draw(hole)
    for yy in np.linspace(0.14, 0.86, 5):
        for xx in (0.03, 0.97):
            r = w * 0.028
            hd.ellipse([(xx * w - r) * SS, (yy * h - r) * SS,
                        (xx * w + r) * SS, (yy * h + r) * SS], fill=255)
    arr[:, :, 3] = np.where(np.asarray(hole) > 0, 0, arr[:, :, 3])
    im = _grain(Image.fromarray(arr), 41, 7)
    return _finish(im, w, h), (w * 0.5, h * 0.94), (w * 0.5, h * 0.5)


# ---------------------------------------------------------------- cape
def draw_cape(frame, collar_xy, width, height, sway=0.0, flare=0.0, style="white"):
    """Barber cape draped from the collar: pinstripes follow the drape,
    fold shading bands, hem displaced by ``sway`` (spring secondary),
    ``flare`` widens the hem during the chair spin. Drawn in place;
    returns the hem centre."""
    cx, cy = collar_xy
    w, h = width, height
    im = _canvas(w * 1.3, h * 1.1)
    d = ImageDraw.Draw(im)
    ox, oy = w * 0.65, h * 0.05  # collar at (ox, oy) in design space
    hem_w = w * (0.5 + 0.16 * flare)
    left = [(ox - w * 0.16, oy), (ox - w * 0.34, oy + h * 0.30),
            (ox - hem_w + sway * 0.4, oy + h * 0.78),
            (ox - hem_w * 0.92 + sway, oy + h * 0.98)]
    right = [(ox + w * 0.16, oy), (ox + w * 0.34, oy + h * 0.30),
             (ox + hem_w + sway * 0.4, oy + h * 0.78),
             (ox + hem_w * 0.92 + sway, oy + h * 0.98)]
    hem = [(left[-1][0] + (right[-1][0] - left[-1][0]) * u,
            oy + h * (0.98 + 0.035 * math.sin(u * math.pi * 3 + sway * 0.02)))
           for u in np.linspace(0, 1, 13)]
    outline = left + hem[1:] + right[::-1][1:]
    top, bot = ((252, 248, 238, 255), (214, 204, 182, 255)) if style == "white" \
        else ((44, 122, 124, 255), (20, 66, 76, 255))
    im.alpha_composite(_vgrad_poly(im.size, outline, top, bot))
    d = ImageDraw.Draw(im)
    # pinstripes following drape curves, clipped by re-stroking inside only
    clip = Image.new("L", im.size, 0)
    ImageDraw.Draw(clip).polygon([(x * SS, y * SS) for x, y in outline], fill=255)
    stripes = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(stripes)
    for i, u in enumerate(np.linspace(-0.85, 0.85, 11)):
        top_x = ox + u * w * 0.15
        hem_x = ox + sway + u * hem_w * 0.92
        col = ((44, 122, 124, 120) if i % 2 == 0 else (206, 84, 64, 110)) if style == "white" else ((246, 232, 196, 150) if i % 2 == 0 else (206, 84, 64, 140))
        pts = [(lerp_x, oy + h * v) for v, lerp_x in
               [(v, top_x + (hem_x - top_x) * v ** 1.25 + math.sin(v * 5 + u * 4) * w * 0.012)
                for v in np.linspace(0.04, 0.97, 16)]]
        _line(sd, pts, col, 1.7)
    arr = np.asarray(stripes).copy()
    arr[:, :, 3] = np.minimum(arr[:, :, 3], np.asarray(clip))
    im.alpha_composite(Image.fromarray(arr))
    d = ImageDraw.Draw(im)
    # fold shadow bands + warm key light on the left drape
    for u, alpha in ((-0.45, 45), (0.0, 55), (0.45, 45)) if style == "white" else ((-0.45, 70), (0.0, 90), (0.45, 70)):
        pts = [(ox + u * w * (0.15 + 0.35 * v) + sway * v, oy + h * v)
               for v in np.linspace(0.05, 0.96, 12)]
        _line(d, pts, (120, 104, 84, alpha) if style == "white" else (10, 40, 48, alpha), w * 0.030)
    _line(d, [(ox - w * 0.20, oy + h * 0.10), (ox - hem_w * 0.8 + sway * 0.7,
              oy + h * 0.85)], (190, 230, 220, 75), w * 0.028)
    _poly(d, outline, None, INK, 2.6)
    # collar band + snap buttons (cape fastens at the neck, face clear above)
    collar = [(ox - w * 0.17, oy - h * 0.015), (ox + w * 0.17, oy - h * 0.015),
              (ox + w * 0.19, oy + h * 0.075), (ox - w * 0.19, oy + h * 0.075)]
    _poly(d, collar, (246, 232, 196, 255), INK, 2.2)
    for dx in (-0.07, 0.0, 0.07):
        _ell(d, (ox + dx * w - 4, oy + h * 0.018, ox + dx * w + 4, oy + h * 0.052),
             (196, 64, 52, 255), INK, 1.4)
    im = _grain(im, 53, 6)
    out = _finish(im, w * 1.3, h * 1.1)
    frame.alpha_composite(out, (round(cx - ox), round(cy - oy)))
    return (cx + sway, cy + h)


# ---------------------------------------------------------------- chair
def draw_chair_back(frame, cx, seat_y, width, back_h, squash=1.0, sweep=0.0):
    """Barber chair back + headrest behind the sitter. ``sweep`` (-1..1)
    slides the back panel sideways as the chair turns."""
    w = width * squash
    im = _canvas(width * 1.2, back_h * 1.15)
    d = ImageDraw.Draw(im)
    ox = width * 0.6 + sweep * width * 0.16
    back = [(ox - w * 0.42, back_h * 0.16), (ox + w * 0.42, back_h * 0.16),
            (ox + w * 0.46, back_h * 0.98), (ox - w * 0.46, back_h * 0.98)]
    im.alpha_composite(_vgrad_poly(im.size, back, (150, 52, 44, 255),
                                   (96, 30, 28, 255)))
    d = ImageDraw.Draw(im)
    for u in (-0.24, 0.0, 0.24):  # stitched channels
        _line(d, [(ox + u * w, back_h * 0.22), (ox + u * w * 1.08, back_h * 0.92)],
              (70, 20, 20, 160), 3.0)
        _line(d, [(ox + u * w + 3, back_h * 0.22), (ox + u * w * 1.08 + 3, back_h * 0.92)],
              (220, 120, 100, 130), 1.6)
    _poly(d, back, None, INK, 2.8)
    # headrest on chrome posts
    for dx in (-0.13, 0.13):
        _line(d, [(ox + dx * w, back_h * 0.18), (ox + dx * w, back_h * 0.02)],
              (190, 198, 200, 255), 5.0)
    hr = [(ox - w * 0.26, 0), (ox + w * 0.26, 0), (ox + w * 0.28, back_h * 0.15),
          (ox - w * 0.28, back_h * 0.15)]
    _poly(d, hr, (168, 60, 50, 255), INK, 2.6)
    _line(d, [(ox - w * 0.22, back_h * 0.035), (ox + w * 0.20, back_h * 0.035)],
          (240, 160, 140, 255), 2.6)
    im = _grain(im, 61, 6)
    out = _finish(im, width * 1.2, back_h * 1.15)
    frame.alpha_composite(out, (round(cx - width * 0.6), round(seat_y - back_h)))


def draw_chair_front(frame, cx, seat_y, width, floor_y, squash=1.0):
    """Seat cushion edge, armrests, hydraulic column, footrest, star base.
    Drawn after the sitter's cape so he sits *in* the chair."""
    w = width * squash
    # painted on a supersampled layer (helpers author in SS space), then placed
    layer = _canvas(width * 1.3, floor_y - seat_y + 140)
    d = ImageDraw.Draw(layer)
    cx0, seat0, floor0 = cx, seat_y, floor_y
    cx, seat_y, floor_y = width * 0.65, 80, 80 + (floor_y - seat_y)
    # hydraulic column + base (behind footrest, above floor shadow)
    _poly(d, [(cx - 13, seat_y + 26), (cx + 13, seat_y + 26),
              (cx + 9, floor_y - 26), (cx - 9, floor_y - 26)],
          (150, 160, 164, 255), INK, 2.2)
    _line(d, [(cx - 6, seat_y + 34), (cx - 4, floor_y - 34)], (235, 242, 242, 255), 3.0)
    _ell(d, (cx - w * 0.34, floor_y - 30, cx + w * 0.34, floor_y - 2),
         (70, 76, 80, 255), INK, 2.4)
    _ell(d, (cx - w * 0.30, floor_y - 30, cx + w * 0.30, floor_y - 12),
         (150, 160, 164, 255), None)
    # footrest bar where Amin's feet plant
    fy = floor_y - 58
    for dx in (-0.20, 0.20):
        _line(d, [(cx + dx * w * 0.6, seat_y + 40), (cx + dx * w, fy)],
              (120, 130, 134, 255), 6.0)
    _poly(d, [(cx - w * 0.30, fy), (cx + w * 0.30, fy), (cx + w * 0.26, fy + 16),
              (cx - w * 0.26, fy + 16)], (96, 104, 108, 255), INK, 2.2)
    for i in range(7):
        x = cx + (i - 3) * w * 0.075
        _line(d, [(x, fy + 3), (x, fy + 13)], (200, 210, 212, 255), 2.0)
    # seat cushion front edge
    _poly(d, [(cx - w * 0.48, seat_y), (cx + w * 0.48, seat_y),
              (cx + w * 0.44, seat_y + 34), (cx - w * 0.44, seat_y + 34)],
          (128, 42, 38, 255), INK, 2.6)
    _line(d, [(cx - w * 0.44, seat_y + 7), (cx + w * 0.44, seat_y + 7)],
          (226, 128, 108, 255), 3.0)
    # armrests
    for s in (-1, 1):
        ax = cx + s * w * 0.50
        _line(d, [(ax, seat_y + 26), (ax, seat_y - 52)], (120, 130, 134, 255), 7.0)
        _poly(d, [(ax - 34, seat_y - 66), (ax + 34, seat_y - 66),
                  (ax + 30, seat_y - 46), (ax - 30, seat_y - 46)],
              (150, 52, 44, 255), INK, 2.4)
        _line(d, [(ax - 28, seat_y - 61), (ax + 26, seat_y - 61)],
              (240, 160, 140, 255), 2.6)
    out = _finish(layer, width * 1.3, floor_y - 80 + 140)
    frame.alpha_composite(out, (round(cx0 - width * 0.65), round(seat0 - 80)))
    return floor0 - 58  # footrest top y (feet plant here)
