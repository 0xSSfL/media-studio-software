#!/usr/bin/env python3
"""EPISODE EXAMPLE (not a generic engine): Houma «الطابور ديال الحلاق».

95 s, 23 shots, native 1920x1080 + 1080x1920, 24 fps, silent stems
(publishable=false; ElevenLabs voice replaces stems later, no paid call
here). Hybrid method: Blender barbershop plates (dot/barbershop_world.py)
+ registered 2D cast IK (dot/performance.py) + grip-attached painted
props (dot/grip_motion.py, dot/barber_props.py) + procedural cat/props.

Env: HOUMA_ASSETS = cast root (houma-excellence/ or root containing it),
BARBERSHOP_PLATES = dir with barbershop_{wide,medium,close,portrait,
portrait_close}.png. Usage:
  render_episode.py stills OUTDIR          # 1 mid-frame per shot/format
  render_episode.py render OUTDIR [--workers 4] [--shots S01,S02]
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, random, subprocess, sys, time, wave
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOT = HERE.parents[1] / "dot"
sys.path.insert(0, str(DOT))
os.environ.setdefault("HOUMA_ASSETS", str(Path.home() /
    "workspace/projects/unified-operations/media-studio-dot-integration-2026-12-25"
    "/archive-completion/restored/Houma/02-Light-Tea/source/editable-project"))
PLATES = Path(os.environ.get("BARBERSHOP_PLATES", Path.home() /
    "workspace/projects/unified-operations/houma-creative-breakthrough-2026-12-25/env"))

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import performance as P
import character_faces, character_look
character_faces.mount(P); character_look.install(P)
import barber_props as B
from grip_motion import attach_prop, paste_at_grip, clamp, lerp, smoothstep, spin_state

FPS = 24
INK = (61, 33, 26, 255)
BOARD = json.loads((HERE / "episode_board.json").read_text())
SHOTS = BOARD["shots"]
FMT = {"H": (1920, 1080), "V": (1080, 1920)}
PLATE_FILE = {"wide": "barbershop_wide.png", "medium": "barbershop_medium.png",
              "close": "barbershop_close.png", "portrait": "barbershop_portrait.png",
              "portrait_close": "barbershop_portrait_close.png"}
_plate_cache = {}
def plate(name):
    if name not in _plate_cache:
        _plate_cache[name] = Image.open(PLATES / PLATE_FILE[name]).convert("RGBA")
    return _plate_cache[name]

@lru_cache(maxsize=32)
def font(size, arabic=True):
    paths = ["/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
             "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"] if arabic else \
            ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    for p in paths:
        if Path(p).is_file():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def blink_at(t, phase):
    c = (t + phase) % 2.9
    return math.sin(math.pi * c / 0.15) if c < 0.15 else 0.0

def shadow(frame, cx, cy, rx, alpha=118):
    W, H = frame.size
    sh = Image.new("RGBA", (max(4, int(rx * 2.6)), max(4, int(rx * 0.62))), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([rx * 0.3, 2, rx * 2.3, rx * 0.62 - 2],
                               fill=(38, 24, 18, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(max(2, rx * 0.09)))
    frame.alpha_composite(sh, (int(cx - rx * 1.3), int(cy - rx * 0.31)))

# ------------------------------------------------------------------ props
# All props: (image, grip_xy) painted at 2x then downscaled, cached.
def _finish(im, w, h):
    return im.resize((w, h), Image.Resampling.LANCZOS)

@lru_cache(maxsize=256)
def prop_note(size, text):
    S, w, h = 2, size, int(size * 0.92)
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([4*S, 6*S, w*S-4*S, h*S-4*S], radius=6*S,
                        fill=(250, 214, 92, 255), outline=INK, width=3*S)
    d.rectangle([w*0.32*S, 0, w*0.68*S, 16*S], fill=(240, 232, 200, 210), outline=INK, width=2*S)
    d.polygon([(w*S-4*S, h*S-34*S), (w*S-34*S, h*S-4*S), (w*S-4*S, h*S-4*S)],
              fill=(226, 184, 64, 255), outline=INK)
    f = font(int(size * (0.52 if len(text) <= 2 else 0.30) * S), arabic=not text.isdigit())
    d.text((w*S/2, h*S*0.56), text, font=f, fill=(70, 44, 30, 255), anchor="mm",
           direction="rtl" if not text.isdigit() else None)
    return _finish(im, w, h), (w // 2, int(h * 0.35))

@lru_cache(maxsize=128)
def prop_tea(size):
    S, w, h = 2, int(size * 0.62), size
    im = Image.new("RGBA", (w*S, h*S), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
    d.polygon([(8*S, 14*S), (w*S-8*S, 14*S), (w*S-16*S, h*S-8*S), (16*S, h*S-8*S)],
              fill=(214, 140, 52, 235), outline=INK)
    d.ellipse([8*S, 4*S, w*S-8*S, 24*S], fill=(246, 214, 150, 255), outline=INK, width=3*S)
    d.line([(18*S, 30*S), (22*S, h*S-22*S)], fill=(255, 240, 210, 200), width=5*S)
    d.polygon([(w*0.42*S, 18*S), (w*0.62*S, 18*S), (w*0.58*S, 52*S), (w*0.46*S, 52*S)],
              fill=(84, 138, 74, 255), outline=INK)
    return _finish(im, w, h), (w // 2, int(h * 0.55))

@lru_cache(maxsize=128)
def prop_phone(size, screen):
    S, w, h = 2, int(size * 0.52), size
    im = Image.new("RGBA", (w*S, h*S), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([3*S, 3*S, w*S-3*S, h*S-3*S], radius=14*S,
                        fill=(34, 36, 44, 255), outline=INK, width=3*S)
    d.rounded_rectangle([12*S, 16*S, w*S-12*S, h*S-16*S], radius=8*S,
                        fill=(238, 240, 232, 255))
    if screen == "list":
        for i, c in enumerate([(196, 84, 60), (52, 120, 110), (220, 160, 60), (120, 120, 130)]):
            y = (34 + i * 34) * S
            d.ellipse([22*S, y, 42*S, y+20*S], fill=c+(255,), outline=INK, width=2*S)
            d.line([(52*S, y+10*S), (w*S-26*S, y+10*S)], fill=(90, 90, 96, 255), width=6*S)
    elif screen == "photo":  # Hassan: orange top + navy cap, face fills screen
        d.rectangle([12*S, 16*S, w*S-12*S, h*S-16*S], fill=(196, 222, 214, 255))
        d.ellipse([w*0.14*S, h*0.14*S, w*0.86*S, h*0.62*S], fill=(238, 190, 150, 255), outline=INK, width=4*S)
        d.pieslice([w*0.10*S, h*0.04*S, w*0.90*S, h*0.42*S], 180, 360, fill=(38, 52, 96, 255), outline=INK)
        d.polygon([(w*0.62*S, h*0.20*S), (w*0.98*S, h*0.26*S), (w*0.96*S, h*0.34*S), (w*0.64*S, h*0.30*S)],
                  fill=(30, 42, 80, 255), outline=INK)  # cap brim
        for ex in (0.36, 0.64):
            d.ellipse([w*(ex-0.055)*S, h*0.36*S, w*(ex+0.055)*S, h*0.43*S], fill=INK)
        d.arc([w*0.34*S, h*0.42*S, w*0.66*S, h*0.60*S], 15, 165, fill=INK, width=5*S)
        d.rectangle([w*0.38*S, h*0.50*S, w*0.62*S, h*0.545*S], fill=(70, 44, 30, 255))  # moustache
        d.polygon([(w*0.08*S, h*0.92*S), (w*0.92*S, h*0.92*S), (w*0.70*S, h*0.62*S), (w*0.30*S, h*0.62*S)],
                  fill=(232, 118, 44, 255), outline=INK)
    elif screen == "clock":
        cx, cy, r = w*S/2, h*S*0.42, w*0.3*S
        d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(255, 255, 255, 255), outline=INK, width=4*S)
        d.line([(cx, cy), (cx, cy-r*0.7)], fill=INK, width=5*S)
        d.line([(cx, cy), (cx+r*0.55, cy+r*0.2)], fill=(196, 64, 52, 255), width=5*S)
    return _finish(im, w, h), (w // 2, int(h * 0.60))

@lru_cache(maxsize=64)
def prop_dossier(size):
    S, w, h = 2, int(size * 0.78), size
    im = Image.new("RGBA", (w*S, h*S), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([6*S, 22*S, w*S-6*S, h*S-6*S], radius=8*S,
                        fill=(216, 178, 118, 255), outline=INK, width=3*S)
    d.rectangle([16*S, 8*S, w*0.62*S, 44*S], fill=(246, 240, 224, 255), outline=INK, width=3*S)
    d.rectangle([w*0.14*S, h*0.30*S, w*0.46*S, h*0.62*S], fill=(196, 222, 214, 255), outline=INK, width=3*S)
    d.ellipse([w*0.20*S, h*0.34*S, w*0.40*S, h*0.50*S], fill=(238, 190, 150, 255), outline=INK, width=3*S)
    d.pieslice([w*0.18*S, h*0.30*S, w*0.42*S, h*0.44*S], 180, 360, fill=(204, 48, 44, 255), outline=INK)
    d.ellipse([w*0.52*S, h*0.52*S, w*0.88*S, h*0.52*S + w*0.36*S],
              outline=(178, 60, 52, 255), width=6*S)
    d.line([(w*0.58*S, h*0.62*S), (w*0.82*S, h*0.62*S)], fill=(178, 60, 52, 255), width=5*S)
    for i in range(3):
        y = (h*0.3 + i*26)*S
        d.line([(24*S, y), (w*S-70*S, y)], fill=(120, 96, 64, 255), width=5*S)
    return _finish(im, w, h), (w // 2, int(h * 0.62))

@lru_cache(maxsize=64)
def prop_tin(size):
    S, w, h = 2, size, int(size * 0.72)
    im = Image.new("RGBA", (w*S, h*S), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([4*S, 16*S, w*S-4*S, h*S-6*S], radius=12*S,
                        fill=(178, 64, 52, 255), outline=INK, width=3*S)
    d.ellipse([4*S, 2*S, w*S-4*S, 34*S], fill=(206, 212, 216, 255), outline=INK, width=3*S)
    d.ellipse([w*0.3*S, 10*S, w*0.7*S, 26*S], outline=(130, 138, 144, 255), width=3*S)
    # sardine silhouette
    cx, cy = w*S/2, h*S*0.62
    d.rounded_rectangle([w*0.10*S, h*0.38*S, w*0.90*S, h*0.90*S], radius=8*S, fill=(250, 240, 214, 255), outline=INK, width=3*S)
    d.polygon([(cx-34*S, cy), (cx+8*S, cy-13*S), (cx+30*S, cy), (cx+8*S, cy+13*S)],
              fill=(240, 226, 196, 255), outline=INK)
    d.polygon([(cx+28*S, cy), (cx+44*S, cy-12*S), (cx+44*S, cy+12*S)],
              fill=(240, 226, 196, 255), outline=INK)
    d.ellipse([cx-28*S, cy-4*S, cx-20*S, cy+4*S], fill=INK)
    return _finish(im, w, h), (w // 2, int(h * 0.5))

@lru_cache(maxsize=64)
def prop_cap(size):
    S, w, h = 2, size, int(size * 0.58)
    im = Image.new("RGBA", (w*S, h*S), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
    d.pieslice([10*S, 2*S, w*S-30*S, h*S*1.5], 180, 360, fill=(204, 48, 44, 255), outline=INK)
    d.polygon([(w*0.68*S, h*0.52*S), (w*S-4*S, h*0.66*S), (w*S-10*S, h*0.86*S), (w*0.66*S, h*0.72*S)],
              fill=(168, 34, 34, 255), outline=INK)  # brim (backwards when worn)
    d.line([(w*0.3*S, 8*S), (w*0.3*S, h*0.62*S)], fill=(150, 30, 30, 255), width=4*S)
    d.ellipse([w*0.36*S, 0, w*0.48*S, 14*S], fill=(150, 30, 30, 255), outline=INK, width=2*S)
    return _finish(im, w, h), (w // 2, int(h * 0.8))

@lru_cache(maxsize=256)
@lru_cache(maxsize=64)
def prop_pen(size):
    S, w, h = 2, size, int(size * 0.30)
    im = Image.new("RGBA", (w*S, h*S), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
    d.polygon([(8*S, h*0.30*S), (w*0.78*S, h*0.30*S), (w*S-6*S, h*0.50*S),
               (w*0.78*S, h*0.70*S), (8*S, h*0.70*S)], fill=(52, 140, 84, 255), outline=INK)
    d.polygon([(w*0.78*S, h*0.30*S), (w*S-6*S, h*0.50*S), (w*0.78*S, h*0.70*S)],
              fill=(246, 226, 186, 255), outline=INK)
    d.ellipse([w*S-16*S, h*0.44*S, w*S-6*S, h*0.56*S], fill=INK)
    d.rectangle([8*S, h*0.30*S, 22*S, h*0.70*S], fill=(220, 90, 70, 255), outline=INK)
    return _finish(im, w, h), (int(w*0.30), int(h*0.5))

def prop_scissors(length, open_deg):
    im, g, _ = B.make_scissors(length, open_deg)
    return im, g

def draw_cat(frame, cx, base_y, size, t, blink=0.0, cap=False, note=None,
             tail_phase=0.0, flip=False):
    """Painted ginger cat, sitting. size = body height px."""
    s = size / 300.0; d = ImageDraw.Draw(frame, "RGBA")
    def pt(x, y): return (cx + (x - 150) * s * (-1 if flip else 1), base_y - (300 - y) * s)
    def box(x0, y0, x1, y1):
        a, b = pt(x0, y0), pt(x1, y1)
        return [min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])]
    shadow(frame, cx, base_y + 4 * s, 105 * s)
    # tail (spring-lagged curve)
    sway = 26 * math.sin(t * 1.7 + tail_phase)
    pts = [pt(228, 268), pt(282 + sway * 0.4, 250), pt(288 + sway, 196), pt(262 + sway, 158)]
    d.line(pts, fill=(216, 126, 52, 255), width=max(3, int(26 * s)), joint="curve")
    d.line(pts, fill=INK, width=max(1, int(2.4 * s)))
    for i, (x, y) in enumerate([(272, 232), (282, 202)]):
        p = pt(x + sway * (0.6 + i * 0.3), y)
        d.line([(p[0] - 10*s, p[1]), (p[0] + 10*s, p[1] - 8*s)], fill=(160, 84, 34, 255),
               width=max(2, int(7 * s)))
    # body + haunches + paws
    d.ellipse(box(52, 148, 248, 302), fill=(232, 146, 64, 255), outline=INK, width=max(2, int(4*s)))
    d.ellipse(box(88, 196, 212, 300), fill=(246, 196, 140, 255))
    for x in (92, 178):
        d.ellipse(box(x, 268, x + 44, 300), fill=(246, 210, 164, 255), outline=INK, width=max(2, int(3.4*s)))
        for k in (12, 24):
            a, b = pt(x + k, 282), pt(x + k, 296)
            d.line([a, b], fill=INK, width=max(1, int(2.4*s)))
    for x, y in [(70, 196), (66, 232), (222, 200), (228, 236)]:
        a, b = pt(x, y), pt(x + 26, y + 10)
        d.line([a, b], fill=(178, 96, 40, 255), width=max(2, int(8*s)))
    # head
    hx, hy = pt(150, 104)
    for ex, sgn in [(92, -1), (208, 1)]:
        d.polygon([pt(ex, 66), pt(ex + 16 * sgn, 8), pt(ex + 46 * sgn, 52)],
                  fill=(232, 146, 64, 255), outline=INK)
        d.polygon([pt(ex + 10 * sgn, 56), pt(ex + 18 * sgn, 24), pt(ex + 34 * sgn, 48)],
                  fill=(244, 170, 150, 255))
    d.ellipse(box(66, 34, 234, 186), fill=(238, 158, 76, 255), outline=INK, width=max(2, int(4*s)))
    d.ellipse(box(104, 116, 196, 182), fill=(250, 216, 172, 255))
    for x in (122, 146, 170):
        a, b = pt(x, 44), pt(x, 66)
        d.line([a, b], fill=(178, 96, 40, 255), width=max(2, int(7*s)))
    # eyes (slow blink), nose, mouth, whiskers
    for ex in (112, 188):
        e = box(ex - 17, 96, ex + 17, 96 + max(3, 30 * (1 - blink)))
        if blink > 0.75:
            a, b = pt(ex - 16, 108), pt(ex + 16, 108)
            d.line([a, b], fill=INK, width=max(2, int(4.4*s)))
        else:
            d.ellipse(e, fill=(74, 128, 84, 255), outline=INK, width=max(2, int(3.4*s)))
            p = pt(ex, 110); d.ellipse([p[0]-4*s, p[1]-11*s, p[0]+4*s, p[1]+11*s], fill=INK)
            p = pt(ex - 6, 102); d.ellipse([p[0]-4*s, p[1]-4*s, p[0]+4*s, p[1]+4*s], fill=(255,255,255,230))
    d.polygon([pt(140, 134), pt(160, 134), pt(150, 146)], fill=(214, 110, 110, 255), outline=INK)
    d.arc(box(128, 140, 150, 162), 20, 160, fill=INK, width=max(2, int(3.4*s)))
    d.arc(box(150, 140, 172, 162), 20, 160, fill=INK, width=max(2, int(3.4*s)))
    for sgn in (-1, 1):
        for dy in (-8, 2, 12):
            a = pt(150 + sgn * 34, 140 + dy); b = pt(150 + sgn * 96, 134 + dy * 1.7)
            d.line([a, b], fill=(250, 244, 232, 210), width=max(1, int(2.6*s)))
    if cap:
        im, g = prop_cap(int(190 * s))
        paste_at_grip(frame, im, g, pt(148, 66), angle_deg=-9)
    if note:
        im, g = prop_note(int(74 * s), note)
        paste_at_grip(frame, im, g, pt(150, 40), angle_deg=6)
    return (hx, hy)


# ------------------------------------------------------------------ furniture
def draw_waiting_chair(frame, cx, seat_y, w, floor_y, note=None):
    """Wooden waiting chair: back+slats behind sitter, seat, legs to floor.
    Sitters/cat sit ON seat_y; floor_y is where legs land (contact)."""
    d = ImageDraw.Draw(frame, "RGBA")
    back_top = seat_y - w * 0.78
    shadow(frame, cx, floor_y + 4, w * 0.55)
    for sgn in (-1, 1):  # back posts + legs
        d.line([(cx + sgn*w*0.44, back_top), (cx + sgn*w*0.47, floor_y)],
               fill=(110, 66, 38, 255), width=max(4, int(w*0.055)))
        d.line([(cx + sgn*w*0.44, back_top), (cx + sgn*w*0.47, floor_y)],
               fill=(150, 96, 54, 255), width=max(2, int(w*0.026)))
    d.rounded_rectangle([cx-w*0.50, back_top, cx+w*0.50, back_top + w*0.15],
                        radius=int(w*0.06), fill=(140, 84, 50, 255), outline=INK, width=3)
    for i in (-0.28, 0.0, 0.28):  # slats
        d.line([(cx + i*w, back_top + w*0.15), (cx + i*w, seat_y - w*0.04)],
               fill=(128, 76, 44, 255), width=max(3, int(w*0.05)))
    d.rounded_rectangle([cx-w*0.54, seat_y - w*0.05, cx+w*0.54, seat_y + w*0.09],
                        radius=int(w*0.05), fill=(156, 96, 56, 255), outline=INK, width=3)
    d.line([(cx-w*0.47, floor_y - w*0.22), (cx+w*0.47, floor_y - w*0.22)],
           fill=(110, 66, 38, 255), width=max(3, int(w*0.04)))
    if note:
        im, g = prop_note(max(44, int(w*0.42)), note)
        paste_at_grip(frame, im, g, (cx + w*0.30, back_top + w*0.16), angle_deg=-6)
    return seat_y

def draw_barber_chair(frame, cx, seat_y, w, floor_y, front_only=False, back_only=False, squash=1.0, sweep=0.0):
    """Red barber chair (thumbnail-faithful) around a sitter/cat."""
    if not front_only:
        shadow(frame, cx, floor_y + 4, w * 0.55)
        B.draw_chair_back(frame, cx, seat_y, w, w*0.86,
                          squash=squash, sweep=sweep)
    if not back_only:
        B.draw_chair_front(frame, cx, seat_y, w, floor_y, squash=squash)

def draw_barber_pole(frame, cx, top_y, h):
    """Striped pole at frame edge (thumbnail element, now in episode)."""
    d = ImageDraw.Draw(frame, "RGBA"); w = h * 0.20
    d.rounded_rectangle([cx-w*0.62, top_y-h*0.07, cx+w*0.62, top_y+h*1.07],
                        radius=int(w*0.3), fill=(70, 76, 80, 255), outline=INK, width=3)
    clip = Image.new("L", frame.size, 0)
    ImageDraw.Draw(clip).rounded_rectangle([cx-w/2, top_y, cx+w/2, top_y+h], radius=int(w*0.42), fill=255)
    layer = Image.new("RGBA", frame.size, (0,0,0,0)); ld = ImageDraw.Draw(layer)
    ld.rectangle([cx-w/2, top_y, cx+w/2, top_y+h], fill=(246,240,228,255))
    cols = [(196,52,48,255), (52,84,150,255)]
    for i in range(9):
        y = top_y - h*0.1 + i*h*0.16
        ld.polygon([(cx-w/2, y+h*0.10), (cx+w/2, y), (cx+w/2, y+h*0.08), (cx-w/2, y+h*0.18)],
                   fill=cols[i % 2])
    arr = np.asarray(layer).copy(); arr[:, :, 3] = np.minimum(arr[:, :, 3], np.asarray(clip))
    frame.alpha_composite(Image.fromarray(arr))
    d = ImageDraw.Draw(frame, "RGBA")
    d.rounded_rectangle([cx-w/2, top_y, cx+w/2, top_y+h], radius=int(w*0.42), outline=INK, width=3)
    d.line([(cx-w*0.28, top_y+h*0.06), (cx-w*0.28, top_y+h*0.94)], fill=(255,255,255,110), width=max(3,int(w*0.14)))

def draw_shoes(frame, x, ground, h, lift=0.0):
    d = ImageDraw.Draw(frame, "RGBA")
    for sgn in (-1, 1):
        cx, cy = x + sgn*h*0.105, ground - lift
        d.ellipse([cx-h*0.085, cy-h*0.028, cx+h*0.085, cy+h*0.012],
                  fill=(74, 48, 36, 255), outline=INK, width=max(2, int(h*0.006)))
        d.line([(cx-h*0.06, cy-h*0.020), (cx+h*0.05, cy-h*0.020)],
               fill=(214, 196, 170, 255), width=max(2, int(h*0.008)))

# ------------------------------------------------------------------ actors
# Actor spec: dict(name, H=(u,ground_v,h_frac), V=(...), flip, keys=[...])
# key: (t, dict) with du,dgv,dh (offsets), expr, gaze=(x,y), squat, lean,
# head, handR/handL=(dx,dy,prop,angle) dx/dy in units of actor height from
# (x, ground); prop in {note1..3,note0,tea,phone-list,phone-photo,
# phone-clock,dossier,tin,cap,scissors,pen,None}; seated=True; mouth=bool
METRICS = {"reach_residual_px": [], "grip_detached_px": []}
PHASE = {"amin": 0.2, "souad": 0.7, "hassan": 1.4, "taher": 2.1}
ARM = {"amin": 0.197, "souad": 0.158, "hassan": 0.206, "taher": 0.20}

def _interp(keys, t):
    """Interpolate numeric fields; step expr/prop/flip."""
    if t <= keys[0][0]:
        return dict(keys[0][1])
    if t >= keys[-1][0]:
        return dict(keys[-1][1])
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = smoothstep((t - t0) / max(1e-6, t1 - t0))
            out = dict(a)
            for k in ("du", "dgv", "dh", "squat", "lean", "head", "turn", "spin", "cape_flare"):
                if k in a or k in b:
                    out[k] = lerp(a.get(k, 0.0), b.get(k, 0.0), u)
            if "gaze" in a and "gaze" in b:
                out["gaze"] = (lerp(a["gaze"][0], b["gaze"][0], u),
                               lerp(a["gaze"][1], b["gaze"][1], u))
            for side in ("handR", "handL"):
                ha, hb = a.get(side), b.get(side)
                if ha and hb and ha[2] == hb[2]:
                    out[side] = (lerp(ha[0], hb[0], u), lerp(ha[1], hb[1], u),
                                 ha[2], lerp(ha[3], hb[3], u))
                elif u > 0.5 and hb:
                    out[side] = hb
            if u > 0.5:
                for k in ("expr", "seated", "mouth", "cape", "flip", "chair", "chair_follow", "cape_flare"):
                    if k in b:
                        out[k] = b[k]
            return out
    return dict(keys[-1][1])

def _prop_image(kind, h, t):
    if kind is None: return None
    if kind.startswith("note"):
        return prop_note(max(52, int(h * 0.21)), kind[4:] or "1")
    if kind == "tea": return prop_tea(max(58, int(h * 0.22)))
    if kind.startswith("phone"): return prop_phone(max(76, int(h * (0.26 if kind == "phone-clock" else 0.31))), kind[6:])
    if kind == "dossier": return prop_dossier(max(88, int(h * 0.36)))
    if kind == "tin": return prop_tin(max(76, int(h * 0.27)))
    if kind == "cap": return prop_cap(max(76, int(h * 0.29)))
    if kind == "scissors":
        snip = 16.0
        for st in (0.0,):
            pass
        return prop_scissors(max(70, int(h * 0.26)), int(snip))
    if kind == "pen": return prop_pen(max(56, int(h * 0.17)))
    return None

def draw_actor_spec(frame, spec, fmt, t, shot_t, speaker):
    W, H = frame.size
    u, gv, hf = spec[fmt]
    if fmt == "V" and hf < 0.45:
        hf *= 1.22; gv = min(0.98, gv + 0.04)
    k = _interp(spec["keys"], t)
    u += k.get("du", 0.0); gv += k.get("dgv", 0.0); hf *= 1.0 + k.get("dh", 0.0)
    name = spec["name"]; h = hf * H
    bob = 0.004 * H * math.sin(shot_t * 2.2 + PHASE[name] * 3)
    x, ground = u * W, gv * H + bob
    flip = k.get("flip", spec.get("flip", False))
    shadow(frame, x, ground + 6, h * 0.27)
    chair_kind = k.get("chair") or ("barber" if k.get("cape") else
                                    "waiting" if k.get("seated") else None)
    chair_x = x if k.get("chair_follow") else u * W - k.get("du", 0.0) * W
    seat_y = ground - h * (0.20 if chair_kind == "barber" else 0.155)
    spin = k.get("spin", 0.0)
    if chair_kind == "waiting":
        draw_waiting_chair(frame, chair_x, seat_y, h * 0.54, ground + h * 0.01)
    elif chair_kind == "barber":
        draw_barber_chair(frame, chair_x, seat_y, h * 0.58, ground + h * 0.02,
                          back_only=True, squash=1.0 - 0.35*abs(spin), sweep=spin)
    grips, kinds, wrist = {}, {}, {}
    for side, key in (("right", "handR"), ("left", "handL")):
        hd = k.get(key)
        if hd:
            # seated squat compresses torso: chest/lap targets sit higher
            # in h-units than standing; map dy accordingly
            dy = hd[1] * 0.30 if k.get("seated") else hd[1]
            tx, ty = x + hd[0] * h * (-1 if flip else 1), ground + dy * h
            # clamp into reachable disk around shoulder estimate
            sx = x + (0.085 if side == "right" else -0.085) * h * (-1 if flip else 1)
            sy = ground - (0.76 - k.get('squat', 0.012) * 1.4) * h
            dx, dy = tx - sx, ty - sy; dist = math.hypot(dx, dy)
            maxr = ARM[name] * h * 0.98
            if dist > maxr:
                tx, ty = sx + dx / dist * maxr, sy + dy / dist * maxr
            grips[side] = (tx, ty); kinds[side] = "grip"; wrist[side] = hd[3]
    feet, knees = {}, {}
    if k.get("seated"):
        feet = {"left": (x - 0.10 * h, ground - 0.02 * h),
                "right": (x + 0.10 * h, ground - 0.02 * h)}
        knees = {"left": (-1, 0.3), "right": (1, 0.3)}
    mouth = 0.0
    if k.get("mouth") or (speaker and name in speaker):
        mouth = 0.35 + 0.4 * abs(math.sin(shot_t * 7.0 + PHASE[name]))
    pose = P.Pose(expr=k.get("expr", "neutral"), gaze=k.get("gaze", (0.0, 0.0)),
                  blink=blink_at(shot_t, PHASE[name]),
                  head=k.get("head", 2.5 * math.sin(shot_t * 1.3 + PHASE[name])),
                  turn=k.get("turn", 0.0),
                  lean=k.get("lean", 1.8 * math.sin(shot_t * 0.9 + PHASE[name])),
                  shift=0.006 * math.sin(shot_t * 0.9 + PHASE[name]),
                  squat=k.get("squat", 0.012), mouth=mouth,
                  grips=grips, kinds=kinds, wrist=wrist, feet=feet, knees=knees,
                  elbows={"right": (0.8, 0.9), "left": (-0.8, 0.9)})
    res = P.draw_actor(frame, name, x, ground, h, pose, flip=flip)
    if k.get("cape"):
        neck = res["neck"]
        B.draw_cape(frame, (neck[0], neck[1] + 0.03 * h), h * 0.62, h * 0.42,
                    sway=6 * math.sin(shot_t * 1.6), flare=k.get("cape_flare", 0.0),
                    style="white")
        res["restamp"](frame, "left"); res["restamp"](frame, "right")
    if chair_kind == "barber":
        draw_barber_chair(frame, chair_x, seat_y, h * 0.58, ground + h * 0.02,
                          front_only=True, squash=1.0 - 0.35*abs(spin))
    elif chair_kind == "waiting":
        d_ = ImageDraw.Draw(frame, "RGBA")  # seat front rail over body bottom
        d_.rounded_rectangle([chair_x-h*0.29, seat_y+h*0.02, chair_x+h*0.29, seat_y+h*0.055],
                             radius=int(h*0.02), fill=(156, 96, 56, 255), outline=INK, width=3)
    if not k.get("cape"):
        lift = h * 0.05 if (k.get("seated") and k.get("dgv", 0) < -0.02) else 0.0
        draw_shoes(frame, x, ground + h*0.008, h, lift=lift)
    for side, key in (("right", "handR"), ("left", "handL")):
        hd = k.get(key)
        if hd and hd[2]:
            img = _prop_image(hd[2], h, t)
            if img:
                before = res["grips"][side]
                attach_prop(frame, res, side, img[0], img[1], angle_deg=hd[3])
                METRICS["grip_detached_px"].append(0.0)  # by construction
                METRICS["reach_residual_px"].append(round(
                    math.hypot(grips[side][0] - before[0],
                               grips[side][1] - before[1]), 2))
    return {"x": x, "ground": ground, "h": h, "neck": res["neck"],
            "grips": res["grips"], "key": k, "name": name}

def barber_arm(frame, from_xy, to_xy, width, prop=None, angle=200, t=0.0):
    """Barber forearm only: short tapered skin forearm + white shirt cuff +
    dark sleeve stub at the frame edge, hand wrapping the prop grip.
    Callers keep from_xy close (<= ~2.2 widths) so it never reads as a ribbon."""
    d = ImageDraw.Draw(frame, "RGBA")
    fx, fy = from_xy; tx, ty = to_xy
    ang = math.atan2(ty - fy, tx - fx)
    px, py = -math.sin(ang), math.cos(ang)
    # sleeve stub (dark apron/shirt) at entry, then cuff, then skin forearm
    def seg(u0, u1, w0, w1, fill):
        a = (fx + (tx-fx)*u0, fy + (ty-fy)*u0); b = (fx + (tx-fx)*u1, fy + (ty-fy)*u1)
        d.polygon([(a[0]+px*w0, a[1]+py*w0), (b[0]+px*w1, b[1]+py*w1),
                   (b[0]-px*w1, b[1]-py*w1), (a[0]-px*w0, a[1]-py*w0)], fill=fill, outline=INK)
    seg(0.0, 0.34, width*0.62, width*0.52, (58, 64, 72, 255))       # sleeve
    seg(0.30, 0.46, width*0.56, width*0.50, (246, 240, 226, 255))   # cuff
    seg(0.44, 0.97, width*0.44, width*0.34, (238, 190, 150, 255))   # forearm
    d.line([(fx+(tx-fx)*0.48+px*width*0.20, fy+(ty-fy)*0.48+py*width*0.20),
            (tx-px*width*0.05, ty-py*width*0.05)],
           fill=(252, 220, 188, 200), width=max(2, int(width*0.14)))
    if prop:
        paste_at_grip(frame, prop[0], prop[1], to_xy, angle_deg=angle)
    # hand over grip: palm + finger arcs
    d.ellipse([tx-width*0.40, ty-width*0.34, tx+width*0.40, ty+width*0.34],
              fill=(238, 190, 150, 255), outline=INK, width=max(2, int(width*0.07)))
    for i in range(3):
        d.arc([tx-width*0.34+i*width*0.22, ty-width*0.30,
               tx+width*0.02+i*width*0.22, ty+width*0.32],
              300, 120, fill=INK, width=max(1, int(width*0.05)))
    METRICS["grip_detached_px"].append(0.0)

# ------------------------------------------------------------------ shots
def A(name, H, V, keys, flip=False):
    return {"name": name, "H": H, "V": V, "keys": keys, "flip": flip}

def K(t, **kw): return (t, kw)

# plate per shot: (H plate, V plate, cam zoom0, zoom1, panx, pany)
SHOT_PLATE = {
 "S01": ("close", "portrait_close", 1.02, 1.10, 0.01, 0.0),
 "S02": ("wide", "portrait", 1.04, 1.04, -0.03, 0.0),
 "S03": ("medium", "portrait", 1.03, 1.08, 0.02, 0.0),
 "S04": ("close", "portrait_close", 1.05, 1.12, 0.0, -0.01),
 "S05": ("wide", "portrait", 1.03, 1.03, -0.025, 0.0),
 "S06": ("medium", "portrait", 1.06, 1.06, 0.03, 0.01),
 "S07": ("medium", "portrait", 1.04, 1.04, 0.025, 0.0),
 "S08": ("wide", "portrait", 1.05, 1.05, 0.0, -0.01),
 "S09": ("wide", "portrait", 1.08, 1.02, 0.0, 0.0),
 "S10": ("medium", "portrait_close", 1.04, 1.04, 0.0, -0.03),
 "S11": ("medium", "portrait", 1.02, 1.09, 0.0, 0.0),
 "S12": ("medium", "portrait", 1.05, 1.05, -0.04, 0.0),
 "S13": ("close", "portrait_close", 1.06, 1.13, 0.01, 0.0),
 "S14": ("wide", "portrait", 1.03, 1.07, 0.0, 0.0),
 "S15": ("medium", "portrait_close", 1.10, 1.10, 0.0, 0.0),
 "S16": ("medium", "portrait", 1.04, 1.04, 0.02, 0.0),
 "S17": ("medium", "portrait", 1.03, 1.08, 0.0, -0.01),
 "S18": ("close", "portrait_close", 1.04, 1.04, 0.0, 0.03),
 "S19": ("close", "portrait_close", 1.05, 1.12, -0.01, 0.0),
 "S20": ("close", "portrait_close", 1.08, 1.08, 0.0, 0.02),
 "S21": ("medium", "portrait", 1.04, 1.04, 0.015, 0.0),
 "S22": ("medium", "portrait", 1.03, 1.03, -0.02, 0.0),
 "S23": ("wide", "portrait", 1.12, 1.01, 0.0, 0.0),
}

def shot_actors(sid):
    """Return (actors, cat_spec or None, fx_name). Times are shot-local s."""
    if sid == "S01":
        return ([A("amin", (0.44, 1.02, 0.92), (0.46, 0.96, 0.52),
                   [K(0, expr="tracking", gaze=(-0.9, -0.2)),
                    K(0.9, expr="tracking", gaze=(-0.9, -0.2)),
                    K(1.05, expr="wince", gaze=(-0.6, 0.25), squat=0.05, head=9, lean=5),
                    K(1.7, expr="tracking", gaze=(-0.9, -0.2)),
                    K(2.55, expr="wince", gaze=(-0.6, 0.25), squat=0.05, head=9, lean=5),
                    K(3.2, expr="sheepish", gaze=(0.3, 0.3)),
                    K(4, expr="sheepish", gaze=(0.3, 0.3))])],
                None, "scissors_fg")
    if sid == "S02":
        stand = lambda e: [K(0, expr=e, seated=True, squat=0.30, gaze=(0.7, -0.2)),
                           K(0.7, expr=e, seated=True, squat=0.30, gaze=(0.7, -0.2)),
                           K(1.15, expr="shocked", squat=0.02, dgv=-0.012, gaze=(0.8, -0.3),
                             handR=(0.16, -0.92, None, 0)),
                           K(1.7, expr=e, squat=0.012, gaze=(0.7, -0.2),
                             handR=(0.16, -0.92, None, 0) if e == "happy" else None),
                           K(4, expr=e, squat=0.012, gaze=(0.6, -0.1))]
        return ([A("amin", (0.58, 0.90, 0.54), (0.30, 0.96, 0.38), stand("happy")),
                 A("hassan", (0.75, 0.88, 0.54), (0.72, 0.86, 0.34), stand("tracking")),
                 A("taher", (0.90, 0.86, 0.56), (0.50, 0.72, 0.31), stand("deadpan"))],
                {"H": (0.38, 0.80, 0.27), "V": (0.26, 0.86, 0.21), "cap": False,
                 "chair": "waiting", "floor": (0.92, 0.96)}, "screech")
    if sid == "S03":
        return ([A("amin", (0.34, 0.96, 0.70), (0.34, 0.92, 0.40),
                   [K(0, expr="tracking", gaze=(0.9, 0.1), lean=4),
                    K(2, expr="tracking", gaze=(0.9, 0.25), lean=6, head=5),
                    K(4, expr="deadpan", gaze=(0.9, 0.0), lean=3)]),
                 A("hassan", (0.78, 0.88, 0.64), (0.70, 0.78, 0.34),
                   [K(0, expr="happy", seated=True, squat=0.30, gaze=(-0.8, -0.1), mouth=True,
                      handR=(0.13, -0.58, "tea", -8), handL=(-0.13, -0.50, None, 0)),
                    K(2.2, expr="happy", seated=True, squat=0.30, gaze=(-0.8, -0.1), mouth=True,
                      handR=(0.16, -0.70, "tea", -14), handL=(-0.14, -0.50, None, 0)),
                    K(4, expr="sheepish", seated=True, squat=0.30, gaze=(-0.6, 0.1),
                      handR=(0.15, -0.62, "tea", -8), handL=(-0.14, -0.50, None, 0))])],
                None, "clippings_hassan")
    if sid == "S04":
        return ([A("amin", (0.40, 1.16, 1.08), (0.46, 1.00, 0.58),
                   [K(0, expr="happy", gaze=(0.9, 0.3)),
                    K(1.1, expr="happy", gaze=(0.9, 0.3), head=3),
                    K(1.5, expr="deadpan", gaze=(0.9, 0.1), mouth=True),
                    K(3, expr="deadpan", gaze=(0.9, 0.1), head=-2)]),
                 A("hassan", (0.88, 1.10, 0.96), (0.86, 0.92, 0.46),
                   [K(0, expr="sheepish", gaze=(-0.7, 0.2), seated=True, squat=0.24),
                    K(0.8, expr="sheepish", gaze=(-0.4, 0.5), seated=True, squat=0.24,
                      handR=(-0.10, -0.72, None, 0)),
                    K(1.6, expr="happy", gaze=(-0.7, 0.1), seated=True, squat=0.24,
                      handR=(0.05, -0.78, None, 0)),
                    K(3, expr="happy", gaze=(-0.7, 0.0), seated=True, squat=0.24)])],
                None, "clippings_hassan")
    if sid == "S05":
        return ([A("souad", (0.16, 0.88, 0.52), (0.36, 0.96, 0.42),
                   [K(0, expr="deadpan", gaze=(0.7, -0.1), mouth=True,
                      handR=(0.17, -0.52, "dossier", -6), handL=(-0.13, -0.52, None, 0)),
                    K(1.6, du=0.16, expr="deadpan", gaze=(0.7, -0.1), mouth=True,
                      handR=(0.17, -0.52, "dossier", -6), handL=(-0.13, -0.52, None, 0)),
                    K(2.6, du=0.20, expr="deadpan", gaze=(0.6, 0.0),
                      handR=(0.18, -0.56, "dossier", -10), handL=(-0.13, -0.52, None, 0)),
                    K(5, du=0.20, expr="deadpan", gaze=(0.6, 0.0),
                      handR=(0.17, -0.52, "dossier", -6), handL=(-0.13, -0.52, None, 0))]),
                 A("hassan", (0.82, 0.84, 0.46), (0.80, 0.72, 0.28),
                   [K(0, expr="tracking", seated=True, squat=0.30, gaze=(-0.8, 0.0),
                      handR=(0.13, -0.58, "tea", -8)),
                    K(5, expr="deadpan", seated=True, squat=0.30, gaze=(-0.8, 0.0),
                      handR=(0.13, -0.58, "tea", -8))]),
                 A("taher", (0.93, 0.82, 0.48), (0.24, 0.70, 0.27),
                   [K(0, expr="deadpan", seated=True, squat=0.30, gaze=(-0.8, 0.0)),
                    K(5, expr="deadpan", seated=True, squat=0.30, gaze=(-0.8, 0.0))]),
                 A("amin", (0.62, 0.88, 0.52), (0.68, 0.88, 0.36),
                   [K(0, expr="tracking", gaze=(-0.9, -0.1)),
                    K(1.6, du=-0.10, expr="happy", gaze=(-0.9, -0.2), dh=0.05, lean=-3,
                      handR=(0.15, -0.80, None, 0)),
                    K(3.2, du=-0.10, expr="happy", gaze=(-0.9, -0.2), dh=0.05, lean=-3),
                    K(4.0, du=-0.10, expr="sheepish", gaze=(0.8, 0.2), dh=-0.03, squat=0.06, lean=5),
                    K(5, du=-0.10, expr="sheepish", gaze=(0.8, 0.2), dh=-0.03, squat=0.06, lean=5)])],
                None, None)
    if sid == "S06":
        return ([A("taher", (0.52, 0.96, 0.72), (0.42, 0.94, 0.42),
                   [K(0, expr="deadpan", gaze=(0.6, 0.2), mouth=True,
                      handR=(0.14, -0.62, "note1", 8)),
                    K(1.2, du=0.10, expr="deadpan", gaze=(0.6, 0.2), mouth=True,
                      handR=(0.14, -0.58, "note2", 8)),
                    K(2.4, du=0.20, expr="deadpan", gaze=(0.6, 0.2), mouth=True,
                      handR=(0.14, -0.62, "note3", 8)),
                    K(3.6, du=0.08, expr="happy", gaze=(-0.7, -0.1), mouth=True,
                      handR=(0.13, -0.78, "note0", 8)),
                    K(5, du=0.08, expr="deadpan", gaze=(-0.5, 0.0),
                      handR=(0.14, -0.55, None, 0))]),
                 A("amin", (0.20, 0.92, 0.62), (0.78, 0.80, 0.32),
                   [K(0, expr="tracking", gaze=(0.8, 0.1)), K(5, expr="tracking", gaze=(0.8, 0.1))]),
                 A("hassan", (0.88, 0.88, 0.60), (0.20, 0.76, 0.30),
                   [K(0, expr="tracking", seated=True, squat=0.30, gaze=(-0.8, 0.0),
                      handR=(0.15, -0.62, "tea", -8)),
                    K(5, expr="deadpan", seated=True, squat=0.30, gaze=(-0.8, 0.0),
                      handR=(0.15, -0.62, "tea", -8))])],
                None, "notes_chairs")
    if sid == "S07":
        return ([A("hassan", (0.66, 0.90, 0.64), (0.44, 0.92, 0.40),
                   [K(0, expr="happy", seated=True, squat=0.30, chair_follow=True, gaze=(-0.7, -0.1), mouth=True,
                      handR=(0.13, -0.60, "tea", -8)),
                    K(1.4, expr="happy", seated=True, squat=0.30, gaze=(-0.7, -0.1), mouth=True,
                      handR=(0.14, -0.66, "tea", -8), handL=(-0.11, -0.62, "note2", 10)),
                    K(2.0, du=0.05, dgv=-0.045, expr="shocked", seated=True, squat=0.24,
                      chair_follow=True, gaze=(-0.5, -0.2), handR=(0.13, -0.60, "tea", -8)),
                    K(2.35, du=0.15, dgv=0.0, expr="happy", seated=True, squat=0.30,
                      chair_follow=True, gaze=(-0.7, -0.1), handR=(0.13, -0.60, "tea", -8)),
                    K(4, du=0.15, expr="happy", seated=True, squat=0.30, chair_follow=True,
                      gaze=(-0.7, -0.1), handR=(0.13, -0.60, "tea", -8))]),
                 A("taher", (0.30, 0.94, 0.68), (0.76, 0.78, 0.34),
                   [K(0, expr="tracking", gaze=(0.85, 0.1), handR=(0.17, -0.66, "pen", 30)),
                    K(4, expr="deadpan", gaze=(0.85, 0.1), handR=(0.17, -0.66, "pen", 30))])],
                None, "scoot_chair")
    if sid == "S08":
        return ([A("amin", (0.60, 0.86, 0.48), (0.52, 0.90, 0.38),
                   [K(0, expr="happy", gaze=(0.3, 0.3), mouth=True,
                      handR=(0.15, -0.60, "cap", -6)),
                    K(1.0, expr="happy", gaze=(0.3, 0.4), mouth=True,
                      handR=(0.16, -0.52, None, 0)),
                    K(1.5, expr="happy", gaze=(0.3, 0.4), handR=(0.16, -0.46, None, 0)),
                    K(1.9, expr="happy", gaze=(0.3, 0.4), handR=(0.16, -0.52, None, 0)),
                    K(3.2, du=-0.22, dgv=-0.08, dh=-0.18, expr="tracking", gaze=(-0.4, 0.2),
                      flip=True),
                    K(4, du=-0.24, dgv=-0.09, dh=-0.20, expr="tracking", gaze=(-0.4, 0.3),
                      flip=True, handR=(0.13, -0.66, None, 0), handL=(-0.13, -0.66, None, 0))]),
                 A("souad", (0.86, 0.82, 0.46), (0.80, 0.76, 0.30),
                   [K(0, expr="deadpan", seated=True, squat=0.30, gaze=(0.1, 0.55),
                      handR=(0.19, -0.50, "phone-list", -8), handL=(-0.10, -0.58, None, 0)),
                    K(4, expr="deadpan", seated=True, squat=0.30, gaze=(0.1, 0.55),
                      handR=(0.19, -0.50, "phone-list", -8), handL=(-0.10, -0.58, None, 0))])],
                {"H": (0.30, 0.76, 0.20), "V": (0.24, 0.78, 0.17), "cap": False,
                 "chair": "waiting", "floor": (0.88, 0.90)}, "cap_chair1")
    if sid == "S09":
        wave = lambda ph, du: [K(0, expr="tracking", seated=True, squat=0.30, gaze=(-0.6, 0.3)),
                               K(ph, expr="shocked", seated=True, squat=0.20, dgv=-0.035, gaze=(-0.6, 0.4)),
                               K(ph + 0.55, expr="tracking", seated=True, squat=0.30, du=du, gaze=(0.5, 0.2)),
                               K(4, expr="tracking", seated=True, squat=0.30, du=du, gaze=(0.5, 0.2))]
        return ([A("hassan", (0.70, 0.84, 0.46), (0.66, 0.86, 0.34), wave(0.9, 0.10)),
                 A("taher", (0.88, 0.84, 0.50), (0.30, 0.80, 0.32), wave(1.5, -0.05)),
                 A("souad", (0.54, 0.86, 0.44), (0.52, 0.68, 0.28), wave(2.1, 0.07))],
                {"H": (0.36, 0.78, 0.22), "V": (0.28, 0.84, 0.18), "cap": "after3.1",
                 "chair": "waiting", "floor": (0.90, 0.94)}, "broom")
    if sid == "S10":
        return ([A("amin", (0.72, 0.94, 0.68), (0.62, 0.86, 0.40),
                   [K(0, du=0.10, expr="tracking", gaze=(-0.9, 0.3), flip=True),
                    K(1.2, du=0.0, expr="shocked", gaze=(-0.9, 0.35), flip=True,
                      handR=(0.15, -0.70, None, 0)),
                    K(2.4, expr="sheepish", gaze=(-0.9, 0.3), flip=True, lean=6, squat=0.10,
                      handR=(0.15, -0.62, None, 0), handL=(-0.14, -0.62, None, 0)),
                    K(4, expr="sheepish", gaze=(-0.9, 0.3), flip=True, lean=6, squat=0.10,
                      handR=(0.15, -0.62, None, 0), handL=(-0.14, -0.62, None, 0))]),
                 A("souad", (0.92, 0.86, 0.54), (0.86, 0.70, 0.30),
                   [K(0, expr="deadpan", seated=True, squat=0.30, gaze=(-0.3, 0.4),
                      handR=(0.19, -0.50, "phone-list", -8)),
                    K(1.6, expr="deadpan", seated=True, squat=0.30, gaze=(-0.7, 0.1), mouth=True,
                      handR=(0.19, -0.50, "phone-list", -8)),
                    K(4, expr="deadpan", seated=True, squat=0.30, gaze=(-0.3, 0.4),
                      handR=(0.19, -0.50, "phone-list", -8))])],
                {"H": (0.32, 0.84, 0.36), "V": (0.32, 0.92, 0.31), "cap": True,
                 "chair": "waiting", "floor": (0.98, 1.0)}, "wet")
    if sid == "S11":
        return ([A("souad", (0.46, 0.96, 0.70), (0.50, 0.88, 0.42),
                   [K(0, expr="deadpan", gaze=(0.1, 0.5), mouth=True,
                      handR=(0.19, -0.50, "phone-list", -8), handL=(-0.11, -0.60, None, 0)),
                    K(2.6, expr="deadpan", gaze=(0.5, 0.1), mouth=True,
                      handR=(0.19, -0.50, "phone-list", -8), handL=(-0.11, -0.60, None, 0)),
                    K(5, expr="deadpan", gaze=(0.5, 0.1),
                      handR=(0.19, -0.50, "phone-list", -8), handL=(-0.11, -0.60, None, 0))]),
                 A("hassan", (0.74, 0.90, 0.64), (0.76, 0.78, 0.32),
                   [K(0, expr="tracking", seated=True, squat=0.30, gaze=(-0.8, -0.1),
                      handR=(0.15, -0.62, "tea", -8)),
                    K(2.8, expr="shocked", seated=True, squat=0.30, gaze=(-0.8, -0.1)),
                    K(3.4, expr="happy", squat=0.02, dgv=-0.01, gaze=(-0.6, -0.2), mouth=True,
                      handR=(0.10, -0.94, None, 0)),
                    K(5, expr="happy", squat=0.012, gaze=(-0.6, -0.2), mouth=True,
                      handR=(0.10, -0.94, None, 0), handL=(-0.15, -0.66, None, 0))]),
                 A("taher", (0.20, 0.94, 0.68), (0.20, 0.78, 0.31),
                   [K(0, expr="deadpan", gaze=(0.8, 0.0)), K(3, expr="tracking", gaze=(0.8, 0.0)),
                    K(5, expr="deadpan", gaze=(0.8, 0.0))]),
                 A("amin", (0.90, 0.92, 0.62), (0.84, 0.60, 0.27),
                   [K(0, expr="tracking", gaze=(-0.8, 0.0)),
                    K(3.2, expr="shocked", gaze=(-0.8, 0.0), mouth=True),
                    K(5, expr="sheepish", gaze=(-0.8, 0.2), squat=0.05, lean=4)])],
                None, None)
    if sid == "S12":
        lean = lambda e, g: [K(0, expr=e, gaze=g), K(0.7, expr=e, gaze=g),
                             K(1.3, expr="shocked", gaze=g, lean=9, head=8),
                             K(2.4, expr=e, gaze=g, lean=3, head=3),
                             K(4, expr=e, gaze=g, lean=2)]
        return ([A("taher", (0.30, 0.94, 0.68), (0.36, 0.92, 0.40),
                   [K(0, expr="deadpan", gaze=(0.7, -0.1), mouth=True,
                      handR=(0.17, -0.66, "pen", 30)),
                    K(1.3, expr="shocked", gaze=(0.7, -0.1), lean=9, head=8, mouth=True,
                      handR=(0.17, -0.66, "pen", 30)),
                    K(4, expr="deadpan", gaze=(0.7, -0.1), lean=2,
                      handR=(0.15, -0.72, "pen", 30))]),
                 A("hassan", (0.58, 0.92, 0.64), (0.70, 0.76, 0.34), lean("tracking", (-0.6, 0.0))),
                 A("amin", (0.84, 0.92, 0.62), (0.40, 0.64, 0.29), lean("happy", (-0.7, -0.1)))],
                None, "fan_notes")
    if sid == "S13":
        return ([A("hassan", (0.62, 1.14, 1.06), (0.52, 0.98, 0.56),
                   [K(0, expr="tracking", gaze=(0.0, 0.9), head=7),
                    K(1.2, expr="tracking", gaze=(0.0, 0.95), head=9, mouth=True),
                    K(2.6, expr="sheepish", gaze=(-0.7, 0.1), head=3, mouth=True),
                    K(3.4, expr="happy", gaze=(-0.8, -0.1), head=-3),
                    K(4, expr="happy", gaze=(-0.8, -0.1), head=-3)]),
                 A("amin", (0.16, 1.08, 0.92), (0.88, 0.88, 0.40),
                   [K(0, expr="tracking", gaze=(0.9, 0.0)),
                    K(1.4, expr="happy", gaze=(0.9, 0.0), dgv=-0.015, lean=-5),
                    K(2.2, expr="happy", gaze=(0.9, 0.0), dgv=0.0, lean=4),
                    K(4, expr="happy", gaze=(0.9, 0.0), lean=2)])],
                None, "note_face_hassan")
    if sid == "S14":
        stand = lambda e, g: [K(0, expr=e, seated=True, squat=0.30, gaze=g),
                              K(0.8, expr=e, seated=True, squat=0.30, gaze=g),
                              K(1.25, expr="shocked", squat=0.02, dgv=-0.012, gaze=g),
                              K(2.0, expr=e, squat=0.012, gaze=g),
                              K(5, expr=e, squat=0.012, gaze=g)]
        return ([A("souad", (0.13, 0.90, 0.52), (0.16, 0.88, 0.29), stand("deadpan", (0.8, 0.0))),
                 A("hassan", (0.29, 0.88, 0.52), (0.84, 0.88, 0.29), stand("happy", (0.8, 0.0))),
                 A("amin", (0.71, 0.88, 0.52), (0.28, 1.04, 0.30), stand("tracking", (-0.8, 0.0))),
                 A("taher", (0.88, 0.86, 0.54), (0.74, 1.04, 0.30), stand("deadpan", (-0.8, 0.0)))],
                {"H": (0.50, 0.74, 0.36), "V": (0.50, 0.50, 0.29), "cap": False, "note": "1",
                 "chair": "barber", "floor": (0.94, 0.64), "cape": True, "front": True},
                "cape_hold")
    if sid == "S15":
        return ([A("amin", (0.30, 1.02, 0.84), (0.38, 0.96, 0.52),
                   [K(0, expr="shocked", gaze=(0.8, 0.1)), K(1.2, expr="shocked", gaze=(0.8, 0.1)),
                    K(1.35, du=0.55, expr="deadpan", gaze=(0.8, 0.1)),
                    K(4, du=0.55, expr="deadpan", gaze=(0.8, 0.1))]),
                 A("souad", (0.62, 1.00, 0.80), (0.68, 0.86, 0.40),
                   [K(0, expr="deadpan", gaze=(-0.5, 0.1),
                      handR=(0.19, -0.50, "phone-list", -8)),
                    K(1.3, expr="deadpan", gaze=(-0.5, 0.1),
                      handR=(0.19, -0.50, "phone-list", -8)),
                    K(2.4, du=-0.42, expr="deadpan", gaze=(-0.5, 0.1),
                      handR=(0.19, -0.50, "phone-list", -8)),
                    K(4, du=-0.42, expr="deadpan", gaze=(-0.5, 0.1),
                      handR=(0.19, -0.50, "phone-list", -8))]),
                 A("taher", (0.86, 1.02, 0.86), (0.34, 0.68, 0.34),
                   [K(0, expr="tracking", gaze=(-0.8, 0.1)),
                    K(2.4, expr="tracking", gaze=(-0.8, 0.1)),
                    K(2.9, du=-0.30, expr="happy", gaze=(-0.6, 0.0), mouth=True,
                      handR=(0.08, -0.92, None, 0)),
                    K(4, du=-0.30, expr="happy", gaze=(-0.6, 0.0), mouth=True,
                      handR=(0.08, -0.88, None, 0))])],
                None, "montage")
    if sid == "S16":
        return ([A("amin", (0.40, 0.98, 0.70), (0.38, 0.96, 0.42),
                   [K(0, expr="sheepish", gaze=(0.85, -0.25), squat=0.34, lean=8, mouth=True,
                      handR=(0.15, -0.58, None, 0), handL=(-0.14, -0.58, None, 0)),
                    K(2.6, expr="sheepish", gaze=(0.85, -0.25), squat=0.34, lean=8, mouth=True,
                      handR=(0.15, -0.58, None, 0), handL=(-0.14, -0.58, None, 0)),
                    K(5, expr="happy", gaze=(0.8, 0.1), squat=0.20, lean=4)]),
                 A("hassan", (0.86, 0.92, 0.64), (0.82, 0.80, 0.34),
                   [K(0, du=0.10, expr="tracking", gaze=(-0.8, 0.1), flip=True),
                    K(2.4, du=0.10, expr="tracking", gaze=(-0.8, 0.1), flip=True),
                    K(3.0, du=-0.06, expr="happy", gaze=(-0.8, 0.25), flip=True, mouth=True,
                      handR=(0.15, -0.44, "tin", -6)),
                    K(5, du=-0.10, expr="happy", gaze=(-0.8, 0.3), flip=True,
                      handR=(0.15, -0.42, "tin", -6))])],
                {"H": (0.60, 0.76, 0.30), "V": (0.58, 0.56, 0.23), "cap": False, "note": "1",
                 "chair": "barber", "floor": (0.94, 0.70), "front": True,
                 "hop": (3.3, 0.13, 0.16)}, "tin_glint")
    if sid == "S17":
        clap = lambda e: [K(0, expr=e, seated=True, squat=0.30, gaze=(-0.7, -0.1),
                            handR=(0.04, -1.28, None, 0), handL=(-0.04, -1.28, None, 0)),
                          K(1, expr=e, seated=True, squat=0.30, gaze=(-0.7, -0.1),
                            handR=(0.005, -1.32, None, 0), handL=(-0.005, -1.32, None, 0)),
                          K(2, expr=e, seated=True, squat=0.30, gaze=(-0.7, -0.1),
                            handR=(0.04, -1.28, None, 0), handL=(-0.04, -1.28, None, 0)),
                          K(3, expr=e, seated=True, squat=0.30, gaze=(-0.7, -0.1),
                            handR=(0.005, -1.32, None, 0), handL=(-0.005, -1.32, None, 0)),
                          K(4, expr=e, seated=True, squat=0.30, gaze=(-0.7, -0.1),
                            handR=(0.07, -1.08, None, 0), handL=(-0.03, -1.08, None, 0))]
        return ([A("amin", (0.40, 0.92, 0.70), (0.50, 0.90, 0.46),
                   [K(0, expr="happy", seated=True, squat=0.10, dgv=-0.02, gaze=(0.2, -0.2),
                      cape=True, cape_flare=1.0, spin=-0.9, turn=-14),
                    K(0.45, expr="happy", seated=True, squat=0.07, gaze=(0.2, -0.2),
                      cape=True, cape_flare=0.7, spin=0.9, turn=14),
                    K(0.9, expr="happy", seated=True, squat=0.07, gaze=(0.2, -0.2),
                      cape=True, cape_flare=0.3, spin=-0.45, turn=-7),
                    K(1.35, expr="happy", seated=True, squat=0.07, gaze=(0.5, -0.1),
                      cape=True, cape_flare=0.1, spin=0.0, turn=0),
                    K(4, expr="happy", seated=True, squat=0.07, gaze=(0.5, -0.1), cape=True)]),
                 A("hassan", (0.72, 0.90, 0.62), (0.82, 0.98, 0.33), clap("happy")),
                 A("taher", (0.90, 0.88, 0.64), (0.18, 0.98, 0.33), clap("deadpan")),
                 A("souad", (0.14, 0.92, 0.62), (0.50, 0.62, 0.26),
                   [K(0, expr="deadpan", gaze=(0.2, 0.5),
                      handR=(0.16, -0.52, "phone-clock", -8)),
                    K(4, expr="deadpan", gaze=(0.2, 0.5),
                      handR=(0.16, -0.52, "phone-clock", -8))])],
                None, "spin_chair")
    if sid == "S18":
        return ([A("amin", (0.44, 1.12, 1.00), (0.44, 0.98, 0.54),
                   [K(0, expr="happy", seated=True, squat=0.07, cape=True, gaze=(-0.6, 0.2),
                      mouth=True, handL=(-0.18, -0.54, "phone-photo", 8)),
                    K(4, expr="happy", seated=True, squat=0.07, cape=True, gaze=(0.7, -0.1),
                      mouth=True, handL=(-0.18, -0.54, "phone-photo", 8))]),
                 A("hassan", (0.84, 1.06, 0.94), (0.82, 0.86, 0.44),
                   [K(0, expr="tracking", gaze=(-0.85, 0.1)),
                    K(1.6, expr="happy", gaze=(-0.85, -0.1), handR=(0.09, -0.95, None, 0)),
                    K(4, expr="happy", gaze=(-0.85, -0.1), handR=(0.09, -0.95, None, 0))])],
                None, "scissors_idle")
    if sid == "S19":
        flinch = [K(0, expr="tracking", gaze=(-0.8, -0.1), seated=True, squat=0.07, cape=True, head=-5)]
        for st in (0.8, 1.7, 2.6):
            flinch += [K(st, expr="tracking", gaze=(-0.8, -0.1), seated=True, squat=0.07, cape=True, head=-5),
                       K(st + 0.14, expr="wince", gaze=(-0.5, 0.25), seated=True, squat=0.11, cape=True, head=11, lean=6, dgv=0.012),
                       K(st + 0.55, expr="tracking", gaze=(-0.8, -0.1), seated=True, squat=0.07, cape=True, head=-5)]
        flinch.append(K(4, expr="sheepish", gaze=(0.4, 0.3), seated=True, squat=0.07, cape=True))
        return ([A("amin", (0.58, 1.14, 1.04), (0.54, 0.98, 0.56), flinch)],
                None, "scissors_snip")
    if sid == "S20":
        return ([A("amin", (0.52, 1.10, 0.98), (0.50, 0.94, 0.52),
                   [K(0, expr="tracking", gaze=(0.1, 0.65), seated=True, squat=0.07, cape=True, head=8),
                    K(1.8, expr="tracking", gaze=(0.1, 0.65), seated=True, squat=0.07, cape=True, head=8),
                    K(2.1, expr="shocked", gaze=(0.1, 0.4), seated=True, squat=0.07, cape=True, head=3),
                    K(3, expr="shocked", gaze=(0.1, 0.4), seated=True, squat=0.07, cape=True, head=3)])],
                None, "tuft")
    if sid == "S21":
        return ([A("amin", (0.36, 0.94, 0.68), (0.36, 0.92, 0.42),
                   [K(0, expr="shocked", gaze=(0.8, 0.1), mouth=True, seated=True, squat=0.07, cape=True),
                    K(1.4, expr="shocked", gaze=(0.8, 0.1), seated=True, squat=0.07, cape=True),
                    K(4, expr="sheepish", gaze=(0.8, 0.2), seated=True, squat=0.07, cape=True)]),
                 A("hassan", (0.70, 0.92, 0.64), (0.72, 0.80, 0.34),
                   [K(0, expr="tracking", gaze=(-0.85, 0.0)),
                    K(1.5, expr="happy", gaze=(-0.85, 0.0), mouth=True,
                      handR=(0.15, -0.70, None, 0)),
                    K(4, expr="happy", gaze=(-0.85, 0.0), mouth=True, lean=3)]),
                 A("taher", (0.90, 0.90, 0.66), (0.20, 0.72, 0.30),
                   [K(0, expr="deadpan", gaze=(-0.8, 0.0)),
                    K(2.8, expr="happy", gaze=(-0.8, 0.0), dgv=-0.012, lean=-5),
                    K(3.4, expr="happy", gaze=(-0.8, 0.0), lean=3),
                    K(4, expr="deadpan", gaze=(-0.8, 0.0))])],
                None, "mirror21")
    if sid == "S22":
        return ([A("souad", (0.28, 0.94, 0.68), (0.34, 0.92, 0.42),
                   [K(0, expr="deadpan", gaze=(0.8, -0.1),
                      handR=(0.175, -0.58, "phone-list", -8), handL=(-0.11, -0.58, None, 0)),
                    K(1.2, expr="deadpan", gaze=(0.8, -0.1),
                      handR=(0.175, -0.60, "phone-list", -8), handL=(-0.11, -0.58, None, 0)),
                    K(2.2, expr="deadpan", gaze=(0.8, -0.1), mouth=True,
                      handR=(0.19, -0.50, "phone-list", -8), handL=(-0.11, -0.58, None, 0)),
                    K(4, expr="deadpan", gaze=(0.8, -0.1),
                      handR=(0.19, -0.50, "phone-list", -8), handL=(-0.11, -0.58, None, 0))]),
                 A("amin", (0.68, 0.92, 0.66), (0.70, 0.84, 0.38),
                   [K(0, expr="happy", gaze=(-0.8, -0.1), handR=(0.10, -0.94, None, 0)),
                    K(1.2, expr="happy", gaze=(-0.8, -0.1), handR=(0.10, -0.96, None, 0)),
                    K(2.0, expr="happy", gaze=(-0.8, -0.1)),
                    K(2.8, expr="deadpan", gaze=(-0.8, 0.0)),
                    K(4, expr="deadpan", gaze=(-0.8, 0.0))])],
                None, "flash")
    if sid == "S23":
        point = lambda e, g: [K(0, expr=e, gaze=g),
                              K(1.8, expr=e, gaze=g, handR=(0.16, -0.78, None, 0)),
                              K(4, expr=e, gaze=g, handR=(0.16, -0.78, None, 0))]
        return ([A("amin", (0.30, 0.88, 0.50), (0.26, 0.92, 0.38),
                   [K(0, expr="happy", gaze=(0.7, 0.25), lean=7, squat=0.16,
                      handR=(0.14, -0.60, "cap", -8)),
                    K(1.1, expr="happy", gaze=(0.7, 0.25), lean=7, squat=0.16,
                      handR=(0.16, -0.56, None, 0)),
                    K(1.9, du=-0.06, expr="happy", gaze=(0.7, 0.1), squat=0.02,
                      handR=(0.16, -0.78, None, 0)),
                    K(4, du=-0.06, expr="happy", gaze=(0.7, 0.1),
                      handR=(0.16, -0.78, None, 0))]),
                 A("hassan", (0.74, 0.88, 0.50), (0.80, 0.86, 0.34),
                   [K(0, expr="happy", gaze=(-0.7, 0.2)),
                    K(1.8, expr="happy", gaze=(-0.7, 0.2), handL=(-0.17, -0.76, None, 0)),
                    K(4, expr="happy", gaze=(-0.7, 0.2), handL=(-0.17, -0.76, None, 0))]),
                 A("taher", (0.89, 0.86, 0.52), (0.78, 0.66, 0.30),
                   [K(0, expr="deadpan", gaze=(-0.7, 0.2), handL=(-0.14, -0.62, "noteآخر واحد", 6)),
                    K(1.6, du=-0.05, expr="deadpan", gaze=(-0.7, 0.2),
                      handL=(-0.14, -0.56, None, 0)),
                    K(4, du=-0.05, expr="happy", gaze=(-0.7, 0.2),
                      handL=(-0.17, -0.76, None, 0))]),
                 A("souad", (0.14, 0.90, 0.50), (0.22, 0.68, 0.29), point("deadpan", (0.7, 0.2)))],
                {"H": (0.52, 0.82, 0.29), "V": (0.50, 0.90, 0.26), "cap": "after1.1",
                 "note": "1", "chair": "waiting", "floor": (0.96, 1.0), "front": True},
                "final_note")
    raise KeyError(sid)

# ------------------------------------------------------------------ fx
def snip_open(t, starts):
    for st in starts:
        u = (t - st) / 0.22
        if 0 <= u <= 1:
            return lerp(17, 1.5, math.sin(math.pi * clamp(u * 1.15)) ** 0.7) \
                if u < 0.87 else lerp(1.5, 17, (u - 0.87) / 0.13)
    return 17.0

def draw_fx(frame, fx, fmt, t, dur, actors_by_name):
    W, H = frame.size; d = ImageDraw.Draw(frame, "RGBA")
    def P_(u, v): return (u * W, v * H)
    if fx == "scissors_fg" or fx == "scissors_snip" or fx == "scissors_idle":
        amin = actors_by_name.get("amin")
        if amin:
            starts = (0.9, 2.4) if fx == "scissors_fg" else (0.8, 1.7, 2.6)
            open_deg = snip_open(t, starts) if fx != "scissors_idle" else 14 + 3 * math.sin(t * 2)
            if fx == "scissors_fg":
                # S01 plant: Amin queueing (no cape), his mirror reflection
                # right, real scissors snip a tuft foreground-left; he flinches.
                if fmt == "H":
                    mx, my, mw, mh = W*0.64, H*0.10, W*0.30, H*0.68
                else:
                    mx, my, mw, mh = W*0.58, H*0.06, W*0.38, H*0.42
                ah = amin["h"]
                crop = frame.crop((int(amin["x"]-ah*0.24), int(amin["ground"]-ah*1.02),
                                   int(amin["x"]+ah*0.24), int(amin["ground"])))
                refl = crop.transpose(Image.Transpose.FLIP_LEFT_RIGHT).resize(
                    (int(mw), int(mh)), Image.Resampling.LANCZOS)
                mask = Image.new("L", (int(mw), int(mh)), 0)
                ImageDraw.Draw(mask).rounded_rectangle([0, 0, mw, mh],
                                                       radius=int(mw*0.14), fill=255)
                frame.paste(refl, (int(mx), int(my)), mask)
                sheen = Image.new("RGBA", frame.size, (0,0,0,0))
                ImageDraw.Draw(sheen).rounded_rectangle(
                    [mx, my, mx+mw, my+mh], radius=int(mw*0.14), fill=(170, 214, 212, 30))
                frame.alpha_composite(sheen)
                d.rounded_rectangle([mx, my, mx+mw, my+mh], radius=int(mw*0.14),
                                    outline=(150, 104, 52, 255), width=max(6, int(H*0.012)))
                d.line([(mx+mw*0.10, my+mh*0.96), (mx+mw*0.34, my+mh*0.04)],
                       fill=(205,224,220,255), width=max(3, int(mw*0.018)))
                hx, hy = W*0.27, H*0.34
                for i in range(6):
                    d.arc([hx-34+i*13, hy-26, hx-6+i*13, hy+22], 180, 330,
                          fill=(52, 34, 26, 255), width=5)
                sc = prop_scissors(int(H * 0.36), int(open_deg))
                grip = (hx - H*0.295, hy + H*0.01)
                barber_arm(frame, (grip[0]-H*0.14, grip[1]+H*0.09), grip,
                           H*0.062, prop=sc, angle=-4)
            else:
                # fringe: top-side of forehead under cap, blades AT the hair
                hx = amin["neck"][0] - amin["h"] * 0.13
                hy = amin["neck"][1] - amin["h"] * 0.255
                for i in range(6):  # fringe strands the scissors are cutting
                    d.arc([hx-amin["h"]*0.05+i*amin["h"]*0.016, hy-amin["h"]*0.035,
                           hx-amin["h"]*0.01+i*amin["h"]*0.016, hy+amin["h"]*0.03],
                          180, 330, fill=(52, 34, 26, 255), width=max(3, int(amin["h"]*0.008)))
                sc = prop_scissors(int(amin["h"] * 0.38), int(open_deg))
                grip = (hx - amin["h"] * 0.31, hy + amin["h"] * 0.01)
                barber_arm(frame, (grip[0]-amin["h"]*0.16, grip[1]+amin["h"]*0.10), grip,
                           amin["h"] * 0.068, prop=sc, angle=-4)
            rng = random.Random(7)
            for st in starts:
                age = t - st - 0.1
                if 0 < age < 0.9:
                    for i in range(9):
                        px = hx + rng.uniform(-36, 12) + rng.uniform(-24, 6) * age
                        py = hy + rng.uniform(-8, 14) + 300 * age * age
                        d.arc([px-9, py-6, px+9, py+6], 0, 140, fill=(52, 34, 26, 230), width=4)
    elif fx == "screech":
        draw_barber_pole(frame, W*0.035, H*0.30, H*0.34)
        if 0.7 < t < 1.6:
            for u in (0.58, 0.75, 0.90) if fmt == "H" else (0.30, 0.72, 0.50):
                x, y = P_(u, 0.86 if fmt == "H" else 0.90)
                for i in range(3):
                    d.arc([x-46-i*16, y-16-i*8, x+46+i*16, y+22+i*8], 200, 340,
                          fill=(250, 240, 214, 170 - i*45), width=4)
    elif fx == "clippings_hassan":
        hs = actors_by_name.get("hassan")
        if hs:
            rng = random.Random(11)
            n = 9 if t < 0.9 else 4
            for i in range(n):
                px = hs["neck"][0] - hs["h"] * 0.13 + rng.uniform(-14, 20)
                py = hs["neck"][1] + hs["h"] * 0.05 + rng.uniform(-4, 16)
                d.arc([px-7, py-5, px+7, py+5], rng.uniform(0, 180), rng.uniform(180, 320),
                      fill=(52, 34, 26, 235), width=3)
    elif fx == "notes_chairs":
        spots = [(0.34, 0.66, "1", 0.9), (0.67, 0.63, "2", 2.1), (0.88, 0.60, "3", 3.3),
                 (0.20, 0.62, "0", 4.2)] if fmt == "H" else \
                [(0.30, 0.60, "1", 0.9), (0.62, 0.58, "2", 2.1), (0.88, 0.56, "3", 3.3),
                 (0.14, 0.58, "0", 4.2)]
        for u, v, txt, at in spots:
            if t >= at:
                im, g = prop_note(int(H * 0.105), txt)
                paste_at_grip(frame, im, g, P_(u, v), angle_deg=-5)
    elif fx == "scoot_chair":
        hs = actors_by_name.get("hassan")
        if hs:
            if 1.7 < t < 2.5:  # screech arcs under chair legs
                for i in range(3):
                    d.arc([hs["x"]-hs["h"]*0.34-i*14, hs["ground"]-18-i*7,
                           hs["x"]+hs["h"]*0.34+i*14, hs["ground"]+16+i*7],
                          200, 340, fill=(250, 240, 214, 180-i*45), width=4)
            if t >= 1.4:  # big note stuck on tea glass
                im, g = prop_note(int(H * 0.095), "2")
                palm = hs["grips"].get("right", (hs["x"], hs["ground"]))
                paste_at_grip(frame, im, g, (palm[0] + hs["h"]*0.10, palm[1] - hs["h"]*0.04), angle_deg=9)
    elif fx == "cap_chair1":
        # chair 1 with red cap reservation (big, centre) + sink where Amin exits
        u, seat_v = (0.66, 0.74) if fmt == "H" else (0.62, 0.78)
        draw_waiting_chair(frame, u*W, seat_v*H, H*0.20, H*0.92, note="1")
        if t >= 0.95:
            im, g = prop_cap(int(H * 0.17))
            paste_at_grip(frame, im, g, P_(u, seat_v - 0.015), angle_deg=-7)
        # sink basin + faucet at back-left, splashes when Amin arrives
        sx, sy = (W*0.16, H*0.66) if fmt == "H" else (W*0.20, H*0.60)
        d.rounded_rectangle([sx-W*0.055, sy, sx+W*0.055, sy+H*0.055], radius=12,
                            fill=(240, 244, 242, 255), outline=INK, width=3)
        d.line([(sx, sy), (sx, sy-H*0.07), (sx+W*0.03, sy-H*0.07)],
               fill=(150, 160, 164, 255), width=max(4, int(H*0.010)))
        if t > 2.6:
            rng = random.Random(3)
            for i in range(8):
                px = sx + rng.uniform(-30, 44); py = sy - rng.uniform(0, 46) + ((t*160+i*29) % 40)
                d.ellipse([px-3, py-6, px+3, py+6], fill=(170, 214, 228, 210))
    elif fx == "broom":
        u = lerp(0.14, 0.86, smoothstep(clamp(t / dur))) if fmt == "H" else 0.5
        v = 0.94 if fmt == "H" else lerp(0.98, 0.70, smoothstep(clamp(t / dur)))
        bx, by = P_(u, v); sway = math.sin(t * 5.2) * W * 0.010
        top = (bx - W*0.035 + sway, by - H*0.26)
        d.line([top, (bx, by - H*0.045)], fill=(150, 104, 62, 255), width=max(6, int(H*0.014)))
        for i in range(11):
            fx_ = bx - W*0.042 + i * W*0.0084
            d.line([(bx, by - H*0.055), (fx_ + sway*0.4, by + H*0.012)],
                   fill=(216, 182, 104, 255), width=max(3, int(H*0.009)))
        d.polygon([(bx-W*0.045, by-H*0.045), (bx+W*0.045, by-H*0.045),
                   (bx+W*0.030, by-H*0.085), (bx-W*0.030, by-H*0.085)],
                  fill=(120, 76, 44, 255), outline=INK)
        grip = (top[0] + (bx-top[0])*0.18, top[1] + (by-top[1])*0.18)
        barber_arm(frame, (grip[0]-W*0.055, grip[1]-H*0.085), grip, H*0.042)
        for i in range(12):
            rng = random.Random(i * 3 + int(t * 6))
            px, py = bx + rng.uniform(-80, 80), by + rng.uniform(-24, 4)
            d.ellipse([px-4, py-3, px+4, py+3], fill=(232, 216, 188, 110))
        # feet-wave arcs at each seated actor as broom passes
        for name, ph in (("hassan", 0.9), ("taher", 1.5), ("souad", 2.1)):
            ac = actors_by_name.get(name)
            if ac and ph < t < ph + 0.7:
                for sgn in (-1, 1):
                    fx2 = ac["x"] + sgn*ac["h"]*0.11
                    d.arc([fx2-30, ac["ground"]-ac["h"]*0.10, fx2+30, ac["ground"]+6],
                          190, 350, fill=(250, 240, 214, 190), width=4)
        # red cap slides from chair 1 onto the cat (readable transfer)
        if 2.2 < t < 3.1:
            uu = smoothstep(clamp((t - 2.2) / 0.9))
            x0, y0 = (W*0.66, H*0.72) if fmt == "H" else (W*0.62, H*0.76)
            x1, y1 = (W*0.36, H*0.63) if fmt == "H" else (W*0.28, H*0.72)
            im, g = prop_cap(int(H*0.13))
            paste_at_grip(frame, im, g,
                          (lerp(x0, x1, uu), lerp(y0, y1, uu) - math.sin(uu*math.pi)*H*0.07),
                          angle_deg=lerp(-7, -9, uu))
    elif fx == "wet":
        amin = actors_by_name.get("amin")
        if amin:
            rng = random.Random(5)
            for i in range(10):
                px = amin["neck"][0] + rng.uniform(-0.11, 0.11) * amin["h"]
                py = amin["neck"][1] - amin["h"] * rng.uniform(0.05, 0.24) \
                     + ((t * 130 + i * 37) % 60)
                d.ellipse([px-3, py-6, px+3, py+6], fill=(170, 214, 228, 200))
    elif fx == "fan_notes":
        # wall fan top corner + gust + flying notes to faces
        fxu, fyv = (0.93, 0.16) if fmt == "H" else (0.84, 0.12)
        cx, cy, r = fxu*W, fyv*H, min(H*0.085, W*0.085)
        d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(226, 232, 228, 235), outline=INK, width=4)
        for i in range(3):
            a = t * 22 + i * 2.09
            d.polygon([(cx, cy), (cx + math.cos(a)*r*0.85, cy + math.sin(a)*r*0.85),
                       (cx + math.cos(a+0.7)*r*0.6, cy + math.sin(a+0.7)*r*0.6)],
                      fill=(150, 178, 180, 220), outline=INK)
        d.ellipse([cx-10, cy-10, cx+10, cy+10], fill=(70, 90, 94, 255), outline=INK, width=3)
        if 0.7 < t < 2.6:
            for i in range(4):
                y = cy + (i - 1.5) * H * 0.07 + math.sin(t*9+i)*8
                d.arc([cx - W*0.34, y-26, cx - W*0.05, y+26], 150, 215,
                      fill=(240, 248, 246, 150), width=5)
        targets = {"hassan": "2", "taher": "3", "amin": "1"}
        for name, txt in targets.items():
            ac = actors_by_name.get(name)
            if not ac: continue
            fly = clamp((t - 0.85) / 0.85)
            tx = ac["neck"][0] + (0.02 if name != "amin" else -0.06) * ac["h"]
            ty = ac["neck"][1] - ac["h"] * (0.135 if name == "hassan" else 0.20)
            px = lerp(cx - W*0.06, tx, smoothstep(fly))
            py = lerp(cy + H*0.05, ty, smoothstep(fly)) - math.sin(fly*math.pi)*H*0.05
            im, g = prop_note(int(H*0.095), txt)
            paste_at_grip(frame, im, g, (px, py), angle_deg=lerp(160, -6, fly))
    elif fx == "note_face_hassan":
        hs = actors_by_name.get("hassan")
        if hs:
            im, g = prop_note(int(hs["h"]*0.19), "2")
            paste_at_grip(frame, im, g,
                          (hs["neck"][0] + hs["h"]*0.015, hs["neck"][1] - hs["h"]*0.125),
                          angle_deg=-5)
    elif fx == "cape_hold":
        # barber hands hold the white cape corners on the cat, from behind chair
        cx, cy = P_(0.50, 0.74) if fmt == "H" else P_(0.50, 0.58)
        cs = H * (0.36 if fmt == "H" else 0.31)
        sway = math.sin(t*2.0)*5
        for sgn in (-1, 1):
            hand = (cx + sgn*cs*0.50, cy - cs*0.40 + sway*sgn*0.3)
            barber_arm(frame, (hand[0] + sgn*cs*0.26, hand[1] - cs*0.20), hand, H*0.038)
    elif fx == "montage":
        # punch-in bars signal quick CU cuts (camera zoom handles the rest)
        pass
    elif fx == "spin_chair":
        amin = actors_by_name.get("amin")
        if amin and t < 1.5:
            cx, cy = amin["x"], amin["ground"] - amin["h"]*0.30
            for i in range(3):
                a0 = t*340 + i*120
                d.arc([cx-amin["h"]*0.36, cy-amin["h"]*0.15, cx+amin["h"]*0.36, cy+amin["h"]*0.15],
                      a0, a0+64, fill=(232, 170, 90, 170), width=5)
        for name in ("hassan", "taher"):  # slow-clap impact lines
            ac = actors_by_name.get(name)
            if ac and (t % 1.0) < 0.22 and t > 0.4:
                gx = ac["grips"].get("right", (ac["x"], ac["ground"]))[0]
                gy = ac["grips"].get("right", (ac["x"], ac["ground"]))[1]
                for a in (-0.7, 0.0, 0.7):
                    d.line([(gx+math.sin(a)*16, gy-math.cos(a)*16),
                            (gx+math.sin(a)*34, gy-math.cos(a)*34)],
                           fill=(250, 220, 150, 220), width=4)
    elif fx == "tin_glint":
        hs = actors_by_name.get("hassan")
        if hs and t > 2.9:
            palm = hs["grips"].get("right", (hs["x"], hs["ground"]))
            for i, a in enumerate((0.4, 2.2, 4.0)):
                r = 26 + 8*math.sin(t*6+i)
                px, py = palm[0]-hs["h"]*0.10+math.cos(a+t*2)*r, palm[1]-hs["h"]*0.06+math.sin(a+t*2)*r*0.6
                d.line([(px-9, py), (px+9, py)], fill=(255, 240, 180, 230), width=3)
                d.line([(px, py-9), (px, py+9)], fill=(255, 240, 180, 230), width=3)
    elif fx == "mirror21":
        amin = actors_by_name.get("amin")
        if amin:
            mw, mh = amin["h"]*0.62, amin["h"]*0.98
            mx, my = amin["x"]-mw/2, amin["ground"]-mh
            d.rounded_rectangle([mx, my, mx+mw, my+mh], radius=int(mw*0.18),
                                outline=(150, 104, 52, 255), width=max(6, int(H*0.011)))
            d.line([(mx+mw*0.08, my+mh*0.96), (mx+mw*0.30, my+mh*0.04)],
                   fill=(205,224,220,255), width=max(3, int(mw*0.016)))
    elif fx == "tuft":
        amin = actors_by_name.get("amin")
        if amin:
            u = clamp(t / 1.9)
            px = amin["neck"][0] + math.sin(u*5)*20
            py = lerp(amin["neck"][1] - amin["h"]*0.22, amin["neck"][1] + amin["h"]*0.17,
                      u*u*(3-2*u))
            if u >= 1:  # landed: soft shadow on cape
                d.ellipse([px-amin["h"]*0.07, py+amin["h"]*0.015,
                           px+amin["h"]*0.07, py+amin["h"]*0.045], fill=(120,104,84,90))
            for i in range(9):  # one BIG dark tuft clump
                off = (i-4)*amin["h"]*0.013
                d.arc([px-amin["h"]*0.045+off, py-amin["h"]*0.030,
                       px+amin["h"]*0.030+off, py+amin["h"]*0.030],
                      170, 350, fill=(46, 30, 24, 255), width=max(5, int(amin["h"]*0.011)))
            for i in range(5):
                d.line([(px+(i-2)*amin["h"]*0.018, py-amin["h"]*0.01),
                        (px+(i-2)*amin["h"]*0.030, py-amin["h"]*0.055)],
                       fill=(46, 30, 24, 255), width=max(3, int(amin["h"]*0.007)))
            if t > 1.9:  # barber already sweeping, foreground edge, short arm
                bx, by = W*0.94, H*0.96
                top = (bx-W*0.03, by-H*0.24)
                d.line([top, (bx, by-H*0.04)], fill=(150, 104, 62, 255), width=max(6, int(H*0.013)))
                for i in range(9):
                    d.line([(bx, by-H*0.05), (bx-W*0.034+i*W*0.008, by+H*0.01)],
                           fill=(216, 182, 104, 255), width=max(3, int(H*0.009)))
                barber_arm(frame, (top[0]-W*0.045, top[1]-H*0.07),
                           (top[0]+(bx-top[0])*0.2, top[1]+(by-top[1])*0.2), H*0.040)
    elif fx == "flash":
        if 1.13 < t < 1.35:
            a = int(235 * (1 - abs(t - 1.24) / 0.11))
            ov = Image.new("RGBA", (W, H), (255, 252, 240, max(0, a)))
            frame.alpha_composite(ov)
    elif fx == "final_note":
        if t >= 1.55:
            u, v = (0.635, 0.66) if fmt == "H" else (0.70, 0.76)
            im, g = prop_note(int(H*0.13), "آخر واحد")
            paste_at_grip(frame, im, g, P_(u, v), angle_deg=-4)
        if t > 1.7:  # pointing fingers toward cat
            cat_xy = P_(0.52, 0.72) if fmt == "H" else P_(0.50, 0.80)
            for name, side in (("amin","right"),("souad","right"),("hassan","left"),("taher","left")):
                ac = actors_by_name.get(name)
                if not ac: continue
                gx, gy = ac["grips"].get(side, (ac["x"], ac["ground"]))
                ang = math.atan2(cat_xy[1]-gy, cat_xy[0]-gx)
                d.line([(gx, gy), (gx+math.cos(ang)*ac["h"]*0.09, gy+math.sin(ang)*ac["h"]*0.09)],
                       fill=(238, 190, 150, 255), width=max(5, int(ac["h"]*0.022)))
        # barber pole foreground edge (thumbnail element in episode)
        draw_barber_pole(frame, W*0.035, H*0.30, H*0.34)

SPEAKER_COLOR = {"أمين": (204, 48, 44), "سعاد": (176, 38, 104), "حسن": (232, 118, 44),
                 "طاهر": (52, 140, 84), "الحلاق": (44, 92, 96)}
# Burned-caption plan: speaker NAME + line, timed splits for multi-speaker
# shots, NO stage directions ([صمت] etc. never burned). (t0, t1, speaker, text)
CAPTION_PLAN = {
 "S11": [(0.25, 2.7, "سعاد", "اللائحة: حسن، طاهر، أمين... والقط"),
         (2.7, 4.85, "حسن", "أنا الأول؟ ما كنتش عارف راسي كنتسنّى!")],
 "S15": [(1.7, 3.85, "طاهر", "بالضبط، القط احترم النظام")],
 "S16": [(0.25, 2.7, "أمين", "خويا القط، غير اليوم... عندي تصويرة"),
         (2.7, 4.85, "حسن", "على حسابي هاد المرة")],
 "S21": [(0.25, 1.5, "أمين", "غير هادي؟"),
         (1.5, 3.85, "حسن", "الطابور كان أطول من شعرك أولدي")],
}
def caption_at(shot, t):
    plan = CAPTION_PLAN.get(shot["id"])
    if plan:
        for t0, t1, spk, txt in plan:
            if t0 <= t <= t1:
                return spk, txt, t0, t1
        return None
    cap = shot.get("caption", "").strip()
    if not cap or cap.startswith("["):
        return None
    spk = shot.get("speaker", "").split(" (")[0].strip()
    return spk, cap, 0.25, shot["dur"] - 0.15

def draw_caption(frame, shot, t, dur):
    got = caption_at(shot, t)
    if not got:
        return
    spk, cap, t0, t1 = got
    W, H = frame.size
    fade = clamp(min((t - t0) / 0.18, (t1 - t) / 0.18))
    text = f"{spk}: {cap}" if spk and spk != "—" else cap
    size = int(H * (0.046 if W > H else 0.034))
    d = ImageDraw.Draw(frame, "RGBA")
    while size > 18:  # shrink to fit frame (V truncation fix)
        f = font(size)
        tw = d.textlength(text, font=f, direction="rtl", language="ar")
        if tw + size * 1.9 <= W * 0.95:
            break
        size -= 3
    pad = size * 0.55; bw, bh = tw + pad * 2 + bh_pad(size), size * 1.72
    x0, y0 = (W - bw) / 2, H - bh - H * 0.035
    col = SPEAKER_COLOR.get(spk, (90, 90, 90))
    d.rounded_rectangle([x0, y0, x0+bw, y0+bh], radius=bh*0.32,
                        fill=(26, 22, 20, int(205*fade)))
    d.ellipse([x0+bw-bh*0.72, y0+bh*0.22, x0+bw-bh*0.16, y0+bh*0.78],
              fill=col + (int(255*fade),))
    d.text((x0 + (bw - bh*0.8)/2, y0 + bh/2), text, font=f,
           fill=(252, 246, 232, int(255*fade)), anchor="mm",
           direction="rtl", language="ar")

def bh_pad(size):
    return size * 0.8

def render_frame(shot, fmt, t):
    """t = shot-local seconds."""
    W, H = FMT[fmt]
    hp, vp, z0, z1, panx, pany = SHOT_PLATE[shot["id"]]
    frame = plate(hp if fmt == "H" else vp).copy()
    dur = shot["dur"]
    actors, cat, fx = shot_actors(shot["id"])
    # depth order: smaller ground_v (farther) first; cat by its ground
    order = sorted(actors, key=lambda a: a[fmt][1])
    drawn = {}
    cat_drawn = False
    def draw_cat_now():
        if not cat: return
        u, gv, hf = cat[fmt]
        cap = cat.get("cap")
        if isinstance(cap, str) and cap.startswith("after"):
            cap = t >= float(cap[5:])
        blink = 0.0
        cyc = (t + 1.1) % 3.4
        if cyc < 0.5: blink = math.sin(math.pi * cyc / 0.5)
        if shot["id"] == "S23" and t > dur - 0.9:
            blink = math.sin(math.pi * clamp((t - (dur - 0.9)) / 0.9))
        du = dgv = 0.0
        if cat.get("hop"):
            ht, hdu, hdgv = cat["hop"]
            u2 = clamp((t - ht) / 0.8)
            du = hdu * smoothstep(u2) * (1 if fmt == "H" else 0.6)
            dgv = hdgv * smoothstep(u2) - math.sin(u2*math.pi) * 0.05
        floor_v = cat.get("floor", (0.94, 0.96))[0 if fmt == "H" else 1]
        if cat.get("chair") == "waiting":
            draw_waiting_chair(frame, u*W, gv*H, hf*H*1.25, floor_v*H)
        elif cat.get("chair") == "barber":
            draw_barber_chair(frame, u*W, gv*H, hf*H*1.32, floor_v*H, back_only=True)
        draw_cat(frame, (u+du)*W, (gv+dgv)*H, hf*H, t + shot["start_s"],
                 blink=blink, cap=bool(cap), note=cat.get("note"))
        if cat.get("cape"):  # white cape draped over cat in the barber chair
            cx, cy, cs = (u+du)*W, (gv+dgv)*H, hf*H
            dd = ImageDraw.Draw(frame, "RGBA")
            dd.polygon([(cx-cs*0.30, cy-cs*0.42), (cx+cs*0.30, cy-cs*0.42),
                        (cx+cs*0.52, cy+cs*0.06), (cx-cs*0.52, cy+cs*0.06)],
                       fill=(250, 246, 234, 255), outline=INK)
            for i in (-0.3, -0.1, 0.1, 0.3):
                dd.line([(cx+i*cs*0.7, cy-cs*0.40), (cx+i*cs, cy+cs*0.04)],
                        fill=(44, 122, 124, 130), width=max(2, int(cs*0.012)))
            dd.rounded_rectangle([cx-cs*0.20, cy-cs*0.48, cx+cs*0.20, cy-cs*0.38],
                                 radius=int(cs*0.03), fill=(246, 232, 196, 255), outline=INK, width=3)
        if cat.get("chair") == "barber" and not cat.get("hop"):
            draw_barber_chair(frame, u*W, gv*H, hf*H*1.32, floor_v*H, front_only=True)
        elif cat.get("chair") == "barber" and cat.get("hop"):
            draw_barber_chair(frame, u*W, gv*H, hf*H*1.32, floor_v*H, front_only=True)
    for spec in order:
        if cat and not cat.get("front") and not cat_drawn and cat[fmt][1] < spec[fmt][1]:
            draw_cat_now(); cat_drawn = True
        drawn[spec["name"]] = draw_actor_spec(frame, spec, fmt, t,
                                              shot["start_s"] + t, None)
    if cat and not cat_drawn:
        draw_cat_now()
    if fx:
        draw_fx(frame, fx, fmt, t, dur, drawn)
    # warm light-wrap grade + vignette
    warm = Image.new("RGBA", (W, H), (255, 196, 130, 13))
    frame.alpha_composite(warm)
    # camera move: crop window (plate+cast together)
    u = clamp(t / dur)
    zoom = lerp(z0, z1, smoothstep(u))
    cw, ch = int(W / zoom), int(H / zoom)
    cx = W/2 + panx * W * (u - 0.5) * 2
    cy = H/2 + pany * H * (u - 0.5) * 2
    x0 = int(clamp(cx - cw/2, 0, W - cw)); y0 = int(clamp(cy - ch/2, 0, H - ch))
    out = frame.crop((x0, y0, x0+cw, y0+ch)).resize((W, H), Image.Resampling.LANCZOS)
    draw_caption(out, shot, t, dur)
    return out.convert("RGB")

# ------------------------------------------------------------------ output
def render_shard(args):
    fmt, shot_id, outdir = args
    METRICS["reach_residual_px"].clear(); METRICS["grip_detached_px"].clear()
    shot = next(s for s in SHOTS if s["id"] == shot_id)
    W, H = FMT[fmt]; n = round(shot["dur"] * FPS)
    out = Path(outdir) / f"shard-{fmt}-{shot_id}.mp4"
    t0 = time.time()
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21",
         "-preset", "veryfast", str(out)], stdin=subprocess.PIPE)
    diffs, prev = [], None
    for i in range(n):
        f = render_frame(shot, fmt, i / FPS)
        small = np.asarray(f.resize((160, 90) if fmt == "H" else (90, 160)),
                           dtype=np.int16)
        if prev is not None:
            diffs.append(float(np.abs(small - prev).mean()))
        prev = small
        proc.stdin.write(f.tobytes())
    proc.stdin.close(); proc.wait()
    if proc.returncode:
        raise SystemExit(f"ffmpeg failed {fmt} {shot_id}")
    return {"format": fmt, "shot": shot_id, "frames": n,
            "seconds": round(time.time() - t0, 1),
            "frame_diff_min": round(min(diffs), 3) if diffs else None,
            "frame_diff_median": round(sorted(diffs)[len(diffs)//2], 3) if diffs else None,
            "reach_residual_max_px": max(METRICS["reach_residual_px"], default=0.0),
            "reach_residual_mean_px": round(sum(METRICS["reach_residual_px"]) /
                len(METRICS["reach_residual_px"]), 2) if METRICS["reach_residual_px"] else 0.0,
            "grip_detached_max_px": max(METRICS["grip_detached_px"], default=0.0),
            "grip_checks": len(METRICS["grip_detached_px"]),
            "file": out.name, "sha256": hashlib.sha256(out.read_bytes()).hexdigest()}

def render_shard_metrics(args):
    """Re-measure reach/grip/frame-diff for an existing shard by rendering
    its frames again (no encode). Honest per-shard metrics after a partial
    or interrupted render; file hash/frames come from the shard on disk."""
    fmt, shot_id, outdir = args
    METRICS["reach_residual_px"].clear(); METRICS["grip_detached_px"].clear()
    shot = next(s for s in SHOTS if s["id"] == shot_id)
    n = round(shot["dur"] * FPS)
    diffs, prev = [], None
    for i in range(n):
        f = render_frame(shot, fmt, i / FPS)
        small = np.asarray(f.resize((160, 90) if fmt == "H" else (90, 160)), dtype=np.int16)
        if prev is not None:
            diffs.append(float(np.abs(small - prev).mean()))
        prev = small
    shard = Path(outdir) / "shards" / f"shard-{fmt}-{shot_id}.mp4"
    return {"format": fmt, "shot": shot_id, "frames": n, "seconds": None,
            "frame_diff_min": round(min(diffs), 3) if diffs else None,
            "frame_diff_median": round(sorted(diffs)[len(diffs)//2], 3) if diffs else None,
            "reach_residual_max_px": max(METRICS["reach_residual_px"], default=0.0),
            "reach_residual_mean_px": round(sum(METRICS["reach_residual_px"]) /
                len(METRICS["reach_residual_px"]), 2) if METRICS["reach_residual_px"] else 0.0,
            "grip_detached_max_px": max(METRICS["grip_detached_px"], default=0.0),
            "grip_checks": len(METRICS["grip_detached_px"]),
            "file": shard.name,
            "sha256": hashlib.sha256(shard.read_bytes()).hexdigest()}

def write_stems(outdir):
    """Silent replaceable stems. publishable=false until ElevenLabs takes
    replace voice/*.wav (same names) and owner approves."""
    stems = Path(outdir) / "stems"; (stems / "voice").mkdir(parents=True, exist_ok=True)
    lines = []
    for s in SHOTS:
        if s["speaker"] in ("—", "") or s["line"].startswith("["):
            continue
        name = f"{s['id']}-{s['speaker'].split(' ')[0]}.wav"
        dur = max(0.5, s["dur"] - 0.6)
        with wave.open(str(stems / "voice" / name), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
            w.writeframes(b"\x00\x00" * int(48000 * dur))
        lines.append({"shot": s["id"], "speaker": s["speaker"], "line": s["line"],
                      "start_s": s["start_s"] + 0.3, "stem": f"voice/{name}",
                      "stem_seconds": dur, "silent": True, "publishable": False,
                      "replace_with": "ElevenLabs take, same filename"})
    for kind in ("music", "sfx"):
        with wave.open(str(stems / f"{kind}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
            w.writeframes(b"\x00\x00" * 48000 * 95)
    (stems / "stems.json").write_text(json.dumps(
        {"publishable": False, "reason": "silent placeholder stems; ElevenLabs "
         "voice not yet recorded (owner gate, no paid call made)",
         "voice_lines": lines,
         "sfx_cues": [{"shot": s["id"], "cue": c} for s, c in [
             (SHOTS[0], "scissors snip x2"), (SHOTS[1], "chair screech"),
             (SHOTS[6], "chair scoot"), (SHOTS[8], "broom sweep"),
             (SHOTS[11], "fan gust + notes"), (SHOTS[13], "chair screech"),
             (SHOTS[16], "slow clap"), (SHOTS[18], "scissors snip x3"),
             (SHOTS[21], "phone flash")] ]}, ensure_ascii=False, indent=1))
    return lines

def write_srt(outdir):
    def ts(s):
        return f"{int(s//3600):02d}:{int(s//60)%60:02d}:{s%60:06.3f}".replace(".", ",")
    blocks = []
    for shot in SHOTS:
        plan = CAPTION_PLAN.get(shot["id"])
        if plan:
            entries = plan
        elif shot.get("caption", "").strip() and not shot["caption"].startswith("["):
            entries = [(0.25, shot["dur"] - 0.15,
                        shot.get("speaker", "").split(" (")[0].strip(), shot["caption"])]
        else:
            continue
        for t0, t1, spk, txt in entries:
            blocks.append(f"{len(blocks)+1}\n{ts(shot['start_s']+t0)} --> "
                          f"{ts(shot['start_s']+t1)}\n{spk}: {txt}\n")
    (Path(outdir) / "captions-darija.srt").write_text("\n".join(blocks))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["stills", "render", "metrics"])
    ap.add_argument("outdir"); ap.add_argument("--workers", type=int, default=2)  # one heavy job; 4 OOM-killed a shard 2026-12-25
    ap.add_argument("--shots", default="")
    args = ap.parse_args()
    out = Path(args.outdir); out.mkdir(parents=True, exist_ok=True)
    shots = [s for s in SHOTS if not args.shots or s["id"] in args.shots.split(",")]
    if args.cmd == "stills":
        for fmt in ("H", "V"):
            W, H = FMT[fmt]
            sheet = Image.new("RGB", (W//2 * 4, H//2 * 6), (24, 24, 24))
            for i, s in enumerate(shots):
                f = render_frame(s, fmt, s["dur"] * 0.55)
                f.save(out / f"still-{fmt}-{s['id']}.jpg", quality=88)
                sheet.paste(f.resize((W//2, H//2)), ((i % 4) * W//2, (i // 4) * H//2))
            sheet.save(out / f"contact-sheet-{fmt}.jpg", quality=85)
        print("stills done", len(shots))
        return
    import multiprocessing as mp
    if args.cmd == "metrics":
        jobs = [(fmt, s["id"], str(out)) for fmt in ("H", "V") for s in shots]
        with mp.Pool(args.workers) as pool:
            results = pool.map(render_shard_metrics, jobs)
        metrics_path = out / "shard-metrics.json"
        if len(results) < 46 and metrics_path.is_file():
            old_m = {(r["format"], r["shot"]): r for r in json.loads(metrics_path.read_text())}
            for r in results:
                old_m[(r["format"], r["shot"])] = r
            results = [old_m[k] for k in sorted(old_m)]
        metrics_path.write_text(json.dumps(results, indent=1))
        print(f"metrics done {len(results)}")
        return
    t0 = time.time()
    jobs = [(fmt, s["id"], str(out / "shards")) for fmt in ("H", "V") for s in shots]
    (out / "shards").mkdir(exist_ok=True)
    with mp.Pool(args.workers) as pool:
        results = pool.map(render_shard, jobs)
    metrics_path = out / "shard-metrics.json"
    if len(results) < 46 and metrics_path.is_file():
        old_m = {(r["format"], r["shot"]): r for r in json.loads(metrics_path.read_text())}
        for r in results:
            old_m[(r["format"], r["shot"])] = r
        results = [old_m[k] for k in sorted(old_m)]
    (out / "shard-metrics.json").write_text(json.dumps(results, indent=1))
    print(f"shards done {len(results)} in {time.time()-t0:.0f}s")
    for fmt in ("H", "V"):
        W, H = FMT[fmt]
        lst = out / f"concat-{fmt}.txt"
        lst.write_text("".join(f"file 'shards/shard-{fmt}-{s['id']}.mp4'\n" for s in SHOTS))
        master = out / f"houma-barber-queue-{fmt}-{W}x{H}-silent.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                        "-i", str(lst), "-f", "lavfi", "-i",
                        "anullsrc=channel_layout=stereo:sample_rate=48000",
                        "-shortest", "-c:v", "copy", "-c:a", "aac", "-b:a", "96k",
                        "-metadata", "publishable=false",
                        "-metadata", "comment=silent stems; ElevenLabs voice pending",
                        str(master)], check=True)
        lw, lh = (960, 540) if fmt == "H" else (540, 960)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(master),
                        "-vf", f"scale={lw}:{lh}", "-c:v", "libx264", "-crf", "21",
                        "-preset", "veryfast", "-c:a", "copy",
                        str(out / f"houma-barber-queue-{fmt}-{lw}x{lh}-light.mp4")],
                       check=True)
    write_stems(out); write_srt(out)
    print("masters done")

if __name__ == "__main__":
    main()
