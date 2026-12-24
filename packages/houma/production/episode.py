#!/usr/bin/env python3
"""Houma EP2 «المفتاح عند كلشي إلا مولاه» + Phase C compilation builder.
Renderer v2 (renderer.py), clean plates, per-line temporary voice stems,
phrase RTL captions, synth ambience/SFX. Reproducible:
  python3 make_voices.py   # stems (skips existing)
  python3 episode.py ep2   # master 1080x1920 + 720 lightweight + SRT
  python3 episode.py phasec
  python3 episode.py extras  # comparison + thumbnails + contact sheets
"""
import json, math, subprocess, sys, os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from renderer import (Char, camera_frame, plate_to_frame, plate_scale,
                      draw_prop, draw_prop_at_grip, redraw_grip_hand,
                      draw_key, part_img, paste_part, W, H, FPS, OUTL)
from lines import LINES, LINE
import audio_synth as AU

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"; OUT.mkdir(exist_ok=True)
FONT = os.environ.get("HOUMA_FONT", "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf")  # Kufi lacks "." glyph

# ---------- voice stem durations + mouth envelopes ----------
def stem_path(lid, spk): return HERE / "voice" / f"{lid}-{spk}.mp3"
_dur, _env = {}, {}
_cache_file = HERE / "voice" / "timing.json"
_raw_dur = json.loads(_cache_file.read_text()) if _cache_file.exists() else {}
TIME_SCALE = 0.86  # stem pace; atempo in mix, pitch preserved
def line_dur(lid):
    if lid not in _dur:
        if lid not in _raw_dur:
            spk = LINE[lid][1]
            _raw_dur[lid] = float(subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "csv=p=0", str(stem_path(lid, spk))]))
            _cache_file.write_text(json.dumps(_raw_dur))
        _dur[lid] = TIME_SCALE * _raw_dur[lid]
    return _dur[lid]

def line_env(lid):
    if lid not in _env:
        spk = LINE[lid][1]
        raw = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", str(stem_path(lid, spk)),
             "-ac", "1", "-ar", "16000", "-f", "s16le", "-"])
        a = np.frombuffer(raw, np.int16).astype(float) / 32768
        n = max(1, int(len(a) / 16000 * FPS))
        env = np.zeros(n)
        for i in range(n):
            seg = a[int(i*16000/FPS):int((i+1)*16000/FPS)]
            env[i] = np.sqrt((seg**2).mean()) if len(seg) else 0
        env = np.convolve(env, np.ones(3)/3, mode="same")
        _env[lid] = np.clip(env / (np.percentile(env, 92) + 1e-6), 0, 1)
    return _env[lid]

# ---------- shots: plate + camera (varied, not crop-only) ----------
# cam = (cx, cy, zoom) plate coords. Plates: 01 street/hanout, 02 cafe,
# 03 apartment entrance (real doorway), 04 bakery/barber. Morning grade.
SHOTS = {
 "door_wide":  ("03-apartment-entrance-morning.webp", (576, 1220, 1.02)),
 "door_med":   ("03-apartment-entrance-morning.webp", (545, 1120, 1.30)),
 "door_close": ("03-apartment-entrance-morning.webp", (505, 1060, 1.62)),
 "door_ots":   ("03-apartment-entrance-morning.webp", (565, 1100, 1.42)),
 "street_wide":("01-street-hanout-wide-morning.webp", (576, 1240, 1.02)),
 "hanout_med": ("01-street-hanout-wide-morning.webp", (660, 1100, 1.45)),
 "hanout_low": ("01-street-hanout-wide-morning.webp", (620, 1300, 1.22)),
 "cafe_med":   ("02-cafe-corner-morning.webp", (560, 1120, 1.35)),
 "bakery_med": ("04-bakery-barber-morning.webp", (560, 1120, 1.35)),
 "insert_door":("03-apartment-entrance-morning.webp", (575, 980, 2.15)),
}
# default staging (plate x, ground y, height) per location family
STAGE = {
 "door":   {"amin": (350, 1550, 625), "souad": (730, 1550, 595),
            "hassan": (960, 1500, 565), "taher": (880, 1550, 615)},
 "street": {"amin": (320, 1500, 600), "souad": (610, 1500, 570),
            "hassan": (890, 1500, 570), "taher": (750, 1500, 610)},
}
FLIP = {"amin": False, "souad": True, "hassan": True, "taher": True}

def B(line=None, dur=None, shot="door_med", stage="door", cast=("amin",),
      gap=0.18, sfx=(), action=None, expr=None, pose=None, caption=None,
      music=False, title=None):
    return dict(line=line, dur=dur, shot=shot, stage=stage, cast=list(cast),
                gap=gap, sfx=list(sfx), action=action, expr=expr or {},
                pose=pose or {}, caption=caption, music=music, title=title)

# pose keys: x,g,h,flip,walk_from,walk_to,sit,cap_off,bag,crate,drawer,
# tea,env,notebook,rubbish,key,phone,gesture,head_tilt,look (dx sign)
EP2 = [
 # --- Scene 1 cold open ---
 B(dur=1.8, action="cap_insert", caption=None, sfx=[(0.7,"jingle"),(1.6,"jingle")]),
 B("l01", shot="door_close", cast=("amin",), gap=0.5,
   pose={"amin": dict(gesture="cap_pat", rubbish=True)}),
 B(dur=2.4, shot="door_wide", cast=("amin",), action="exit_freeze",
   sfx=[(1.15,"door_click")], pose={"amin": dict(rubbish=True)}),
 B("l02", shot="door_med", cast=("amin",), gap=1.2,
   pose={"amin": dict(gesture="pocket_pat", rubbish=True)}),
 B(dur=1.7, shot="door_close", cast=("amin",), action="phone_ring",
   sfx=[(0.1,"phone_muffled")], pose={"amin": dict(rubbish=True, expr="sad")}),
 B("l03", shot="door_med", cast=("amin",), gap=0.6,
   pose={"amin": dict(gesture="point_door", rubbish=True)}),
 # --- Scene 2 Souad ---
 B("l04", shot="door_wide", cast=("amin","souad"), gap=0.4,
   pose={"amin": dict(rubbish=True), "souad": dict(walk_from=1150, bag=True)}),
 B("l05", shot="door_ots", cast=("amin","souad"),
   pose={"amin": dict(rubbish=True), "souad": dict(bag=True)}),
 B("l06", shot="door_med", cast=("amin","souad"), gap=1.0,
   pose={"amin": dict(rubbish=True), "souad": dict(bag=True)}),
 B("l07", shot="door_close", cast=("amin","souad"),
   pose={"amin": dict(rubbish=True), "souad": dict(bag=True)}),
 B("l08", shot="door_med", cast=("amin","souad"), gap=0.25,
   pose={"amin": dict(rubbish=True), "souad": dict(bag=True)}),
 B("l09", shot="door_ots", cast=("amin","souad"), gap=0.25,
   pose={"amin": dict(rubbish=True), "souad": dict(bag=True)}),
 B("l10", shot="door_med", cast=("amin","souad"), gap=0.25,
   pose={"amin": dict(rubbish=True), "souad": dict(bag=True)}),
 B("l11", shot="door_close", cast=("amin","souad"), gap=0.5,
   pose={"amin": dict(rubbish=True), "souad": dict(bag=True)}),
 B("l12", shot="street_wide", stage="street", cast=("amin","souad"), gap=0.4,
   sfx=[(0.3,"keys_rattle")],
   pose={"amin": dict(x=380, rubbish=True), "souad": dict(x=680, bag_down=True, key=True)}),
 B(dur=2.5, action="key_wont_turn", sfx=[(0.5,"key_scrape"),(1.4,"key_turn_fail")]),
 B("l13", shot="door_med", cast=("amin","souad"), gap=0.4,
   pose={"amin": dict(rubbish=True), "souad": dict(bag_down=True, key=True)}),
 B("l14", shot="door_ots", cast=("amin","souad"),
   pose={"amin": dict(rubbish=True), "souad": dict(bag_down=True, key=True)}),
 B("l15", shot="door_close", cast=("amin","souad"), gap=1.1,
   sfx=[(2.2,"jingle")],
   pose={"amin": dict(rubbish=True, gesture="cap_pat"), "souad": dict(bag_down=True)}),
 # --- Scene 3 Hassan + drawer ---
 B("l16", shot="hanout_low", stage="street", cast=("amin","souad","hassan"),
   pose={"amin": dict(x=300, rubbish=True), "souad": dict(x=560, bag_down=True),
         "hassan": dict(x=900, crate=True)}),
 B("l17", shot="street_wide", stage="street", cast=("amin","souad","hassan"), gap=0.25,
   pose={"amin": dict(x=300, rubbish=True), "souad": dict(x=560, bag_down=True),
         "hassan": dict(x=880, crate=True)}),
 B("l18", shot="hanout_med", stage="street", cast=("amin","souad","hassan"), gap=0.25,
   pose={"amin": dict(x=300, rubbish=True), "souad": dict(x=560, bag_down=True),
         "hassan": dict(x=880)}),
 B("l19", shot="door_med", cast=("amin","souad","hassan"),
   pose={"amin": dict(rubbish=True), "souad": dict(bag_down=True),
         "hassan": dict(x=960)}),
 B("l20", shot="hanout_med", stage="street", cast=("amin","hassan"), gap=0.5,
   sfx=[(0.2,"drawer_thud"),(0.35,"keys_rattle")],
   pose={"amin": dict(x=340, rubbish=True), "hassan": dict(x=820, drawer=True)}),
 B(dur=2.6, action="drawer_topdown", sfx=[(0.2,"keys_rattle"),(1.2,"cat_meow")]),
 B("l21", shot="street_wide", stage="street", cast=("amin","souad","hassan"),
   pose={"amin": dict(x=300, rubbish=True), "souad": dict(x=560, bag_down=True),
         "hassan": dict(x=860, drawer=True)}),
 B("l22", shot="hanout_low", stage="street", cast=("amin","souad","hassan"), gap=0.6,
   pose={"amin": dict(x=300, rubbish=True), "souad": dict(x=560, bag_down=True),
         "hassan": dict(x=860, drawer=True)}),
 # --- Scene 4 Taher + montage ---
 B("l23", shot="door_wide", cast=("amin","souad","hassan","taher"),
   pose={"amin": dict(rubbish=True), "souad": dict(bag_down=True),
         "hassan": dict(x=960), "taher": dict(x=570, g=1245, h=470, flip=False)}),
 B("l24", shot="street_wide", stage="street", cast=("amin","souad","taher"), gap=0.4,
   pose={"amin": dict(x=300, rubbish=True), "souad": dict(x=560, bag_down=True),
         "taher": dict(x=840, walk_from=1150, env=True, notebook=True)}),
 B("l25", shot="door_ots", cast=("amin","taher"),
   pose={"amin": dict(rubbish=True), "taher": dict(env=True, key=True)}),
 B("l26", shot="door_med", cast=("amin","taher"),
   pose={"amin": dict(rubbish=True), "taher": dict(env=True, key=True)}),
 B("l27", shot="door_close", cast=("taher","amin"), gap=0.4,
   pose={"amin": dict(x=300, rubbish=True), "taher": dict(x=720, env=True)}),
 B(dur=1.9, action="blank_label"),
 # silent montage (music + sfx only)
 B(dur=2.2, shot="hanout_med", stage="street", cast=("hassan",), music=True,
   action="montage_brooms", sfx=[(0.9,"broom_fall")], gap=0.05),
 B(dur=2.0, shot="bakery_med", stage="street", cast=("souad",), music=True,
   action="montage_mail", sfx=[(0.7,"mail_slide")], gap=0.05,
   pose={"souad": dict(x=560, flip=False)}),
 B(dur=2.0, shot="door_wide", cast=("taher","amin"), music=True,
   action="montage_pigeon", sfx=[(0.4,"key_turn_fail"),(1.3,"pigeon")], gap=0.05,
   pose={"amin": dict(rubbish=True), "taher": dict(key=True)}),
 B(dur=2.2, shot="insert_door", cast=("amin",), music=True,
   action="montage_double_try", sfx=[(0.3,"key_scrape"),(1.4,"key_scrape")], gap=0.05,
   pose={"amin": dict(x=430, rubbish=True)}),
 B(dur=2.4, shot="cafe_med", stage="street", cast=("amin","souad","hassan","taher"),
   music=True, action="montage_chairs", sfx=[(0.5,"chair_scrape"),(1.4,"chair_scrape")],
   gap=0.3, pose={"amin": dict(x=280, rubbish=True), "souad": dict(x=520, bag_down=True),
                  "hassan": dict(x=920), "taher": dict(x=740)}),
 B("l28", shot="cafe_med", stage="street", cast=("hassan","amin"),
   sfx=[(0.2,"tea_clink")],
   pose={"amin": dict(x=360, rubbish=True), "hassan": dict(x=800, tea=True)}),
 B("l29", shot="door_close", cast=("amin","hassan"),
   pose={"amin": dict(rubbish=True), "hassan": dict(x=900, tea=True)}),
 B("l30", shot="hanout_med", stage="street", cast=("hassan","amin"), gap=0.6,
   pose={"amin": dict(x=340, rubbish=True), "hassan": dict(x=820, notebook=True)}),
 # --- Scene 5 quiet beat ---
 B(dur=1.6, action="clock_insert", sfx=[(0.3,"pop")]),
 B("l31", shot="hanout_low", stage="street", cast=("amin","souad"),
   pose={"amin": dict(x=360, rubbish=True), "souad": dict(x=680, bag_down=True)}),
 B("l32", shot="door_med", cast=("amin","souad"),
   pose={"amin": dict(rubbish=True), "souad": dict(bag_down=True)}),
 B("l33", shot="door_close", cast=("amin","souad"),
   pose={"amin": dict(rubbish=True), "souad": dict(bag_down=True)}),
 B("l34", shot="street_wide", stage="street", cast=("amin","souad","taher"),
   pose={"amin": dict(x=300, rubbish=True), "souad": dict(x=560, bag_down=True),
         "taher": dict(x=850, notebook=True)}),
 B("l35", shot="door_close", cast=("amin","souad"), gap=1.3, action="push_in",
   pose={"amin": dict(rubbish_down=True, sit=1), "souad": dict(bag_down=True)}),
 B("l36", shot="door_med", cast=("amin","souad"), gap=0.8,
   pose={"amin": dict(rubbish_down=True, sit=1), "souad": dict(bag_down=True, sit=1)}),
 B("l37", shot="street_wide", stage="street", cast=("amin","souad","hassan"),
   sfx=[(0.4,"tea_clink")],
   pose={"amin": dict(x=320, sit=1, tea=True), "souad": dict(x=580, sit=1, bag_down=True),
         "hassan": dict(x=880)}),
 # --- Scene 6 jingle payoff ---
 B(dur=2.0, shot="door_close", cast=("amin","souad"), action="head_shake",
   sfx=[(0.8,"jingle")],
   pose={"amin": dict(sit=1, tea=True), "souad": dict(sit=1, bag_down=True)}),
 B("l38", shot="door_med", cast=("amin","souad"),
   pose={"amin": dict(sit=1, tea=True), "souad": dict(sit=1, bag_down=True)}),
 B("l39", shot="door_close", cast=("amin","souad"), gap=0.5,
   pose={"amin": dict(sit=1, tea=True), "souad": dict(sit=1, bag_down=True)}),
 B(dur=1.9, shot="street_wide", stage="street", cast=("amin","souad","hassan","taher"),
   action="head_shake2", sfx=[(0.5,"jingle"),(1.1,"jingle")],
   pose={"amin": dict(x=300, sit=1), "souad": dict(x=540, sit=1, bag_down=True),
         "hassan": dict(x=930), "taher": dict(x=750, notebook=True)}),
 B("l40", shot="door_ots", cast=("taher","amin"), gap=0.6,
   pose={"amin": dict(sit=1), "taher": dict(notebook=True)}),
 B(dur=2.8, action="key_fall", sfx=[(1.0,"jingle")]),
 B("l41", shot="door_close", cast=("amin","souad"), gap=0.4,
   pose={"amin": dict(sit=1, cap_off=True, key=True, gesture="cap_off"), "souad": dict(sit=1, bag_down=True)}),
 B("l42", shot="door_med", cast=("amin","souad"),
   pose={"amin": dict(sit=1, cap_off=True, key=True, gesture="cap_off"), "souad": dict(sit=1, bag_down=True)}),
 B("l43", shot="door_close", cast=("amin","souad"), gap=0.5,
   pose={"amin": dict(sit=1, cap_off=True, key=True, gesture="cap_off"), "souad": dict(sit=1, bag_down=True)}),
 B("l44", shot="street_wide", stage="street", cast=("amin","souad","hassan","taher"),
   pose={"amin": dict(x=280, cap_off=True), "souad": dict(x=520, bag_down=True),
         "hassan": dict(x=920), "taher": dict(x=730, notebook=True)}),
 B(dur=2.3, shot="door_wide", cast=("amin",), action="door_open",
   sfx=[(0.6,"key_turn_fail"),(1.2,"door_click"),(1.7,"phone_buzz")],
   pose={"amin": dict(x=520, key=True)}),
 B("l45", shot="door_med", cast=("amin","souad"), gap=1.2,
   pose={"amin": dict(phone=True), "souad": dict(bag_down=True)}),
 B("l46", shot="hanout_med", stage="street", cast=("hassan","amin"),
   pose={"amin": dict(x=340), "hassan": dict(x=820, notebook=True)}),
 B("l47", shot="cafe_med", stage="street", cast=("amin","souad","hassan","taher"),
   action="final_sticker", sfx=[(0.5,"sticker"),(2.0,"jingle"),(2.6,"cat_meow")],
   gap=1.3,
   pose={"amin": dict(x=270, sit=1, tea=True), "souad": dict(x=500, sit=1, bag_down=True),
         "hassan": dict(x=880, tea=True), "taher": dict(x=700, notebook=True)}),
]

def beat_dur(b):
    if b["line"]:
        return line_dur(b["line"]) + b["gap"]
    return (b["dur"] or 2.0) + (b["gap"] if b["gap"] != 0.18 else 0.0)

def timeline(beats):
    t = 0.0; out = []
    for b in beats:
        d = beat_dur(b); out.append((t, t + d, b)); t += d
    return out, t

# ---------- gestures: (dx, up) in char-height units, mirrored by flip ----------
GEST = {
 "cap_pat": ((-0.02, 0.98), None), "pocket_pat": ((0.16, 0.34), (-0.16, 0.34)),
 "point_door": ((0.40, 0.55), None), "chin": ((0.02, 0.60), None),
 "point_bag": ((0.38, 0.42), None), "shrug": ((0.40, 0.48), (-0.40, 0.48)),
 "hands_up": ((0.36, 0.88), (-0.36, 0.88)), "finger": ((0.26, 0.78), None),
 "tilt": (None, None), "chest": ((0.04, 0.44), None),
 "key_up": ((0.30, 0.82), None), "scratch": ((-0.18, 0.88), None),
 "point_amin": ((0.42, 0.58), None), "grin": ((0.30, 0.62), None),
 "lean_out": ((0.38, 0.60), None), "drawer": ((0.34, 0.40), (-0.34, 0.40)),
 "point_drawer": ((0.40, 0.45), None), "spread": ((0.44, 0.62), (-0.44, 0.62)),
 "glasses": ((0.16, 0.74), None), "envelope": ((0.30, 0.50), None),
 "point_envelope": ((0.34, 0.52), None), "tea_offer": ((0.42, 0.52), None),
 "notebook_pat": ((0.10, 0.36), None), "point_up": ((0.30, 0.98), None),
 "sit_quiet": ((0.20, 0.20), (-0.20, 0.20)), "sit_soft": ((0.22, 0.24), None),
 "tea_give": ((0.42, 0.50), None), "cap_off": ((0.36, 0.44), None),
 "deadpan": (None, None), "phone": ((0.30, 0.42), None),
 "point_cap": ((0.42, 0.72), None), "bag_hold": (None, None),
}
BLINK_PHASE = {"amin": 0.0, "souad": 1.1, "hassan": 2.0, "taher": 0.6}
BLINK_PER = {"amin": 2.9, "souad": 3.4, "hassan": 2.6, "taher": 3.8}

def ease(u): return u*u*(3-2*u)
def clamp01(u): return min(1, max(0, u))

def walk_feet(c, dist, direction):
    """Planted-foot walk: stance foot world-fixed (no slide), swing arcs.
    Returns dict side->(ankle_xy, lift). dist = px travelled (abs)."""
    L = 0.30 * c.h
    out = {}
    for idx, side in enumerate(("left", "right")):
        # step k for this foot: plants at (k*L + L/2) travelled-distance
        k = idx
        while (k + 2) * L <= dist + L:   # advance to current cycle
            if dist < (k + 1) * L: break
            k += 2
        # stance interval [kL,(k+1)L] plant=kL+L/2 ; swing [(k+1)L,(k+2)L]
        if dist < (k + 1) * L:
            plant = k * L + L / 2; lift = 0.0
        else:
            u = clamp01((dist - (k + 1) * L) / L)
            plant = (k * L + L / 2) + ease(u) * 2 * L
            lift = math.sin(u * math.pi) * 0.07 * c.h
        rel = (plant - dist) * direction     # ahead/behind body centre
        side_off = (-0.055 if side == "left" else 0.055) * c.h
        out[side] = ((c.x + rel + side_off, c.ground - 0.025 * c.h), lift)
    return out

def apply_gesture(c, gesture, t, amp=1.0):
    if gesture not in GEST: return
    near, far = GEST[gesture]
    flip_sign = -1 if c.flip else 1
    near_side = "right" if c.flip else "left"
    far_side = "left" if c.flip else "right"
    for spec, side in ((near, near_side), (far, far_side)):
        if spec is None: continue
        dx, up = spec
        wob = math.sin(t * 7.0 + (0 if side == near_side else 1.7)) * 0.018 * amp
        c.hand_target[side] = (c.x + dx * flip_sign * c.h,
                               c.ground - (up + wob) * c.h - c.sitting * 0.16 * c.h)

# ---------- drawn props (cast outline style) ----------
def draw_rubbish_bag(d, cx, top_y, s):
    w, h = 0.20*s, 0.26*s
    d.rounded_rectangle([cx-w/2, top_y+h*0.08, cx+w/2, top_y+h],
                        radius=int(w*0.32), fill=(52, 58, 66, 255),
                        outline=OUTL+(255,), width=max(3, int(s*0.008)))
    d.polygon([(cx-w*0.20, top_y+h*0.14), (cx+w*0.20, top_y+h*0.14),
               (cx, top_y-h*0.06)], fill=(66, 74, 84, 255),
              outline=OUTL+(255,), width=max(3, int(s*0.007)))
    d.ellipse([cx-w*0.16, top_y-h*0.07, cx+w*0.16, top_y+h*0.05],
              fill=(70, 78, 88, 255), outline=OUTL+(255,), width=max(3, int(s*0.007)))

def draw_drawer(d, cx, cy, s, keys=True):
    w, h = 0.54*s, 0.28*s
    d.rounded_rectangle([cx-w/2, cy-h/2, cx+w/2, cy+h/2], radius=int(s*0.02),
                        fill=(146, 96, 54, 255), outline=OUTL+(255,),
                        width=max(4, int(s*0.010)))
    d.rectangle([cx-w/2, cy-h/2, cx+w/2, cy-h*0.18], fill=(110, 70, 38, 255),
                outline=OUTL+(255,), width=max(3, int(s*0.008)))
    if keys:
        rng = np.random.default_rng(3)
        for _ in range(16):
            kx = cx + rng.uniform(-w*0.42, w*0.42)
            ky = cy - h*0.34 + rng.uniform(-h*0.05, h*0.08)
            draw_key(d, kx, ky, s*0.17, angle=rng.uniform(-50, 50),
                     color=(205, 170, 80))
    d.ellipse([cx-s*0.035, cy+h*0.08, cx+s*0.035, cy+h*0.20],
              outline=OUTL+(255,), width=max(3, int(s*0.008)))

def draw_envelope(d, cx, cy, s, label_blank=True):
    w, h = 0.27*s, 0.19*s
    d.rounded_rectangle([cx-w/2, cy-h/2, cx+w/2, cy+h/2], radius=int(s*0.015),
                        fill=(240, 226, 190, 255), outline=OUTL+(255,),
                        width=max(3, int(s*0.008)))
    d.polygon([(cx-w/2, cy-h/2), (cx+w/2, cy-h/2), (cx, cy+h*0.08)],
              fill=(226, 208, 165, 255), outline=OUTL+(255,), width=max(3, int(s*0.007)))
    if label_blank:
        d.rectangle([cx-w*0.26, cy+h*0.10, cx+w*0.26, cy+h*0.34],
                    fill=(250, 246, 232, 255), outline=(170, 155, 120, 255),
                    width=max(2, int(s*0.005)))

def draw_notebook(d, cx, cy, s):
    w, h = 0.20*s, 0.27*s
    d.rounded_rectangle([cx-w/2, cy-h/2, cx+w/2, cy+h/2], radius=int(s*0.015),
                        fill=(64, 96, 140, 255), outline=OUTL+(255,),
                        width=max(3, int(s*0.008)))
    for i in range(4):
        y = cy - h*0.28 + i*h*0.17
        d.line([cx-w*0.34, y, cx+w*0.34, y], fill=(230, 235, 245, 255),
               width=max(2, int(s*0.006)))

def draw_tea(d, cx, cy, s):
    w, h = 0.11*s, 0.16*s
    d.polygon([(cx-w/2, cy-h/2), (cx+w/2, cy-h/2), (cx+w*0.34, cy+h/2),
               (cx-w*0.34, cy+h/2)], fill=(196, 116, 40, 235),
              outline=OUTL+(255,), width=max(3, int(s*0.007)))
    d.ellipse([cx-w/2, cy-h/2-h*0.10, cx+w/2, cy-h/2+h*0.10],
              fill=(232, 160, 70, 255), outline=OUTL+(255,), width=max(2, int(s*0.006)))

def draw_chair(d, cx, ground, s):
    w, h = 0.42*s, 0.52*s; top = ground - h
    col = (90, 150, 190, 255)
    d.rounded_rectangle([cx-w/2, top, cx+w/2, top+h*0.42], radius=int(s*0.03),
                        fill=col, outline=OUTL+(255,), width=max(3, int(s*0.008)))
    d.polygon([(cx-w/2, top+h*0.46), (cx+w/2, top+h*0.46),
               (cx+w*0.42, top+h*0.60), (cx-w*0.42, top+h*0.60)],
              fill=col, outline=OUTL+(255,), width=max(3, int(s*0.008)))
    for dx in (-0.36, 0.36):
        d.line([cx+dx*w, top+h*0.58, cx+dx*w*1.08, ground], fill=OUTL+(255,),
               width=max(4, int(s*0.014)))

def draw_cat(d, cx, ground, s, t, eye_open=0.0):
    """Sitting cat, tail flick; eye_open 0..1."""
    col = (88, 82, 96, 255); w = 0.30*s
    tail_x = cx + w*0.55 + math.sin(t*2.2)*0.03*s
    d.line([cx+w*0.3, ground-0.02*s, tail_x, ground-0.16*s], fill=col,
           width=max(5, int(s*0.035)))
    d.ellipse([cx-w/2, ground-0.34*s, cx+w/2, ground], fill=col,
              outline=OUTL+(255,), width=max(3, int(s*0.008)))
    d.ellipse([cx-w*0.36, ground-0.58*s, cx+w*0.36, ground-0.30*s], fill=col,
              outline=OUTL+(255,), width=max(3, int(s*0.008)))
    for dx in (-0.26, 0.26):
        d.polygon([(cx+dx*w-w*0.14, ground-0.52*s), (cx+dx*w+w*0.10, ground-0.52*s),
                   (cx+dx*w-w*0.02, ground-0.68*s)], fill=col,
                  outline=OUTL+(255,), width=max(2, int(s*0.006)))
    ey = ground - 0.44*s
    for dx in (-0.14, 0.14):
        if eye_open > 0.5:
            d.ellipse([cx+dx*w-0.025*s, ey-0.025*s, cx+dx*w+0.025*s, ey+0.025*s],
                      fill=(240, 200, 90, 255), outline=OUTL+(255,), width=2)
        else:
            d.arc([cx+dx*w-0.04*s, ey-0.03*s, cx+dx*w+0.04*s, ey+0.03*s],
                  15, 165, fill=OUTL+(255,), width=max(2, int(s*0.007)))

# ---------- captions (phrase, RTL, punctuation preserved) ----------
_cap_cache = {}
def draw_caption(frame, text):
    if text not in _cap_cache:
        font = ImageFont.truetype(FONT, 46)
        d0 = ImageDraw.Draw(frame)
        words, lines, cur = text.split(), [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if d0.textlength(trial, font=font) > 880 and cur:
                lines.append(cur); cur = wd
            else:
                cur = trial
        if cur: lines.append(cur)
        _cap_cache[text] = lines
    lines = _cap_cache[text]
    font = ImageFont.truetype(FONT, 46)
    d = ImageDraw.Draw(frame)
    lh = 66; total_h = lh*len(lines) + 30
    y0 = H - 150 - total_h
    widths = [d.textlength(l, font=font) for l in lines]
    bw = max(widths) + 56
    d.rounded_rectangle([(W-bw)/2, y0, (W+bw)/2, y0+total_h], radius=26,
                        fill=(20, 14, 10, 205))
    for i, l in enumerate(lines):
        d.text((W/2, y0 + 15 + i*lh + lh/2 - 6), l, font=font,
               fill=(255, 248, 235, 255), anchor="mm",
               direction="rtl", language="ar")

def draw_title(frame, text, sub=None):
    d = ImageDraw.Draw(frame)
    d.rectangle([0, 0, W, H], fill=(24, 18, 14, 255))
    font = ImageFont.truetype(FONT, 72)
    d.text((W/2, H*0.44), text, font=font, fill=(255, 240, 214, 255),
           anchor="mm", direction="rtl", language="ar")
    if sub:
        f2 = ImageFont.truetype(FONT, 40)
        d.text((W/2, H*0.52), sub, font=f2, fill=(220, 200, 170, 255),
               anchor="mm", direction="rtl", language="ar")

# ---------- insert shots (drawn, cast style) ----------
def insert_frame(action, u, t):
    """u = 0..1 within beat. Returns frame or None."""
    if action == "cap_insert":
        frame, view = camera_frame("03-apartment-entrance-morning.webp",
                                   (470, 900, 2.3))
        d = ImageDraw.Draw(frame)
        # big cap (amin accessory layer) centre, hand tucking key
        cap_full = part_img("amin", "accessory-cap-red")
        bb = cap_full.getbbox(); cap = cap_full.crop(bb)
        paste_part(frame, cap, (cap.width/2, cap.height/2), (640, 880), 2.0, -6)
        d = ImageDraw.Draw(frame)
        kx = 620 + math.sin(u*math.pi)*30
        ky = 700 + ease(clamp01(u*1.6)) * 220
        if u < 0.75:
            draw_key(d, kx, ky, 300, angle=55)
        # fingers
        for i in range(3):
            fx = kx + 60 + i*36
            d.rounded_rectangle([fx, ky-190, fx+30, ky-60], radius=15,
                                fill=(254, 190, 110, 255), outline=OUTL+(255,), width=5)
        if u > 0.8:  # proud pat
            d.ellipse([450, 780, 680, 875], fill=(254, 190, 110, 255),
                      outline=OUTL+(255,), width=6)
        return frame
    if action == "key_wont_turn":
        frame, view = camera_frame("03-apartment-entrance-morning.webp",
                                   (575, 950, 2.4))
        d = ImageDraw.Draw(frame)
        # lock plate + key that will not turn (wiggle, no rotation past stop)
        d.rounded_rectangle([430, 760, 650, 1080], radius=30,
                            fill=(150, 140, 128, 255), outline=OUTL+(255,), width=7)
        d.ellipse([495, 850, 585, 940], fill=(60, 52, 44, 255),
                  outline=OUTL+(255,), width=6)
        wig = math.sin(u*math.pi*6) * 7 * (1-u*0.5) if u > 0.25 else 0
        draw_key(d, 700, 895, 330, angle=180+wig)
        for i in range(3):  # souad fingers on ring
            fx = 800 + i*34
            d.rounded_rectangle([fx, 790, fx+28, 920], radius=14,
                                fill=(254, 190, 110, 255), outline=OUTL+(255,), width=5)
        d.arc([700, 700, 980, 980], 300, 60, fill=(214, 60, 110, 255), width=26)
        return frame
    if action == "drawer_topdown":
        frame = Image.new("RGBA", (W, H), (122, 82, 48, 255))
        d = ImageDraw.Draw(frame)
        for i in range(6):
            y = i*340 + 40
            d.line([0, y, W, y], fill=(100, 66, 38, 255), width=6)
        # drawer filling frame, forty keys
        d.rounded_rectangle([90, 480, 990, 1420], radius=36,
                            fill=(160, 108, 62, 255), outline=OUTL+(255,), width=10)
        d.rounded_rectangle([140, 530, 940, 1370], radius=28,
                            fill=(128, 84, 46, 255), outline=OUTL+(255,), width=7)
        rng = np.random.default_rng(11)
        for _ in range(40):
            draw_key(d, rng.uniform(230, 850), rng.uniform(640, 1260),
                     rng.uniform(150, 210), angle=rng.uniform(0, 360),
                     color=(205, 170, 80))
        # cat paw enters, sits beside (bottom edge)
        if u > 0.45:
            draw_cat(d, 860, 1900, 620, t, eye_open=1 if u < 0.8 else 0)
        return frame
    if action == "blank_label":
        frame, view = camera_frame("03-apartment-entrance-morning.webp",
                                   (600, 1000, 2.2))
        d = ImageDraw.Draw(frame)
        draw_envelope(d, 540, 950, 1500, label_blank=True)
        draw_key(d, 540, 640, 300, angle=-90)
        return frame
    if action == "clock_insert":
        frame, view = camera_frame("01-street-hanout-wide-morning.webp",
                                   (500, 700, 2.0))
        d = ImageDraw.Draw(frame)
        cx, cy, r = 540, 900, 300
        d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(250, 246, 236, 255),
                  outline=OUTL+(255,), width=12)
        for i in range(12):
            a = i*math.pi/6
            d.line([cx+math.sin(a)*r*0.82, cy-math.cos(a)*r*0.82,
                    cx+math.sin(a)*r*0.93, cy-math.cos(a)*r*0.93],
                   fill=OUTL+(255,), width=8)
        # 9:40
        ha = (9 + 40/60) / 12 * 2*math.pi; ma = 40/60 * 2*math.pi
        d.line([cx, cy, cx+math.sin(ha)*r*0.52, cy-math.cos(ha)*r*0.52],
               fill=OUTL+(255,), width=16)
        d.line([cx, cy, cx+math.sin(ma)*r*0.78, cy-math.cos(ma)*r*0.78],
               fill=(190, 50, 40, 255), width=11)
        d.ellipse([cx-18, cy-18, cx+18, cy+18], fill=OUTL+(255,))
        return frame
    if action == "key_fall":
        frame, view = camera_frame("03-apartment-entrance-morning.webp",
                                   (520, 1050, 1.9))
        d = ImageDraw.Draw(frame)
        # palm + cap above, key slides out and lands
        d.ellipse([330, 1180, 750, 1420], fill=(254, 190, 110, 255),
                  outline=OUTL+(255,), width=7)
        for i in range(4):
            fx = 360 + i*95
            d.rounded_rectangle([fx, 1080, fx+62, 1260], radius=30,
                                fill=(254, 190, 110, 255), outline=OUTL+(255,), width=6)
        cap_full = part_img("amin", "accessory-cap-red")
        bb = cap_full.getbbox(); cap = cap_full.crop(bb)
        paste_part(frame, cap, (cap.width/2, cap.height/2), (540, 720), 2.0, 24)
        d = ImageDraw.Draw(frame)
        ky = 860 + ease(clamp01((u-0.25)/0.35)) * 380
        if u > 0.2:
            draw_key(d, 540, ky, 300, angle=70 + u*30)
        return frame
    return None

# ---------- frame renderer ----------
def render_frame(beats_tl, t):
    for (t0, t1, b) in beats_tl:
        if t0 <= t < t1 or (t >= t1 and b is beats_tl[-1][2]):
            break
    lt = t - t0; dur = t1 - t0; u = clamp01(lt / dur)
    if b["title"]:
        frame = Image.new("RGBA", (W, H), (24, 18, 14, 255))
        draw_title(frame, b["title"][0], b["title"][1] if len(b["title"]) > 1 else None)
        return frame
    ins = insert_frame(b["action"], u, t) if b["action"] else None
    if ins is not None:
        if b["caption"]: draw_caption(ins, b["caption"])
        return ins
    plate_name, cam = SHOTS[b["shot"]]
    cx, cy, zoom = cam
    if b["action"] == "push_in":       # slow push saved for emotional beat
        zoom = zoom * (1 + 0.16 * ease(u)); cy -= 30 * ease(u)
    else:                              # gentle drift, never identical framing
        cx += math.sin(t * 0.11) * 6
    frame, view = camera_frame(plate_name, (cx, cy, zoom))
    sc = plate_scale(view)
    stage = STAGE[b["stage"]]
    speaker = LINE[b["line"]][1] if b["line"] else None
    chars = {}
    for name in b["cast"]:
        pose = b["pose"].get(name, {})
        x, g, h = stage[name]
        x = pose.get("x", x); g = pose.get("g", g); h = pose.get("h", h)
        flip = pose.get("flip", FLIP[name])
        walking = False; dist = 0.0; direction = 1
        if "walk_from" in pose:
            wu = ease(clamp01(lt / min(dur, 2.8)))
            x_from = pose["walk_from"]
            x = x_from + (x - x_from) * wu
            dist = abs(x - x_from) * sc
            direction = 1 if pose.get("x", stage[name][0]) > x_from else -1
            flip = direction < 0
            walking = wu < 1.0
        if b["action"] == "exit_freeze" and name == "amin":
            wu = ease(clamp01(lt / 1.15))
            x = 560 + (350 - 560) * wu; dist = abs(x - 560) * sc
            direction = -1; flip = True; walking = wu < 1.0
        if b["action"] == "door_open" and name == "amin":
            wu = ease(clamp01((lt - 1.2) / 1.0))
            x = 520 + (470 - 520) * wu; flip = True
            walking = 0 < wu < 1
            dist = abs(x - 520) * sc; direction = -1
        fx, fy = plate_to_frame((x, g), view)
        c = Char(name, fx, fy, h * sc, flip=flip)
        c.sitting = pose.get("sit", 0)
        c.cap_off = pose.get("cap_off", False)
        # expression / speaking / listening life
        is_spk = (name == speaker)
        line_expr = LINE[b["line"]][3] if (b["line"] and is_spk) else None
        c.expr = b["expr"].get(name, pose.get("expr", line_expr or "neutral"))
        c.mouth_expr = c.expr if is_spk else "neutral"
        c.speaking = is_spk and lt < line_dur(b["line"])
        if c.speaking:
            env = line_env(b["line"]); fi = min(len(env)-1, int(lt / TIME_SCALE * FPS))
            c.mouth_open = float(env[fi])
        # blink (listeners + speaker)
        per = BLINK_PER[name]
        c.blink = 1.0 if ((t + BLINK_PHASE[name]) % per) < 0.13 else 0.0
        # breathing bob (torso/head only, feet planted)
        c.bob = math.sin(t * 1.9 + BLINK_PHASE[name] * 3) * 0.006 * c.h
        if is_spk:
            c.bob += abs(math.sin(lt * 6.5)) * 0.010 * c.h * (c.mouth_open)
        chars[name] = (c, pose, walking, dist, direction)
    # head turn toward speaker / interlocutor
    if speaker and speaker in chars:
        sx = chars[speaker][0].x
        for name, (c, pose, *_ ) in chars.items():
            if name != speaker:
                c.head_turn = max(-1, min(1, (sx - c.x) / 420))
                c.gaze = c.head_turn
                # listener nod near line end (reaction beat)
                if b["line"] and lt > line_dur(b["line"]) - 0.45:
                    c.head_tilt = math.sin((lt - (line_dur(b["line"]) - 0.45)) * 14) * 2.2
            else:
                others = [o.x for n2, (o, *_) in chars.items() if n2 != name]
                if others:
                    c.head_turn = max(-1, min(1, (np.mean(others) - c.x) / 520))
    # gestures + walk + actions
    for name, (c, pose, walking, dist, direction) in chars.items():
        gesture = pose.get("gesture") or (LINE[b["line"]][4] if (b["line"] and name == speaker) else None)
        if walking:
            feet = walk_feet(c, dist, direction)
            for side, (ankle, lift) in feet.items():
                c.foot_target[side] = ankle; c.foot_lift[side] = lift
            c.lean = direction * 3.0
            c.bob -= abs(math.sin(dist / (0.30*c.h) * math.pi)) * 0.012 * c.h
            swing = math.sin(dist / (0.30*c.h) * math.pi)
            near = "right" if c.flip else "left"; far = "left" if c.flip else "right"
            if not pose.get("bag") and not pose.get("rubbish"):
                c.hand_target[near] = (c.x + swing * 0.16 * c.h * direction,
                                       c.ground - 0.30 * c.h)
                c.hand_target[far] = (c.x - swing * 0.16 * c.h * direction,
                                      c.ground - 0.30 * c.h)
            c.head_turn = direction * 0.7
        elif gesture:
            apply_gesture(c, gesture, lt, amp=1.0 if name == speaker else 0.35)
        if b["action"] in ("head_shake", "head_shake2") and name == "amin":
            c.head_tilt = math.sin(lt * 9) * 7 * clamp01(lt / 0.5)
            c.head_turn = math.sin(lt * 9) * 0.8
        if b["action"] == "exit_freeze" and name == "amin" and lt >= 1.15:
            c.expr = "shocked"; c.mouth_expr = "shocked"
            c.head_turn = 0.8; c.flip = False
        if b["action"] == "phone_ring" and name == "amin":
            c.head_turn = 0.85; c.head_tilt = -4
        if b["action"] == "montage_brooms" and name == "hassan":
            if lt > 0.9:
                c.expr = "shocked"; c.head_tilt = math.sin((lt-0.9)*10)*4
                apply_gesture(c, "hands_up", lt)
        if b["action"] == "montage_double_try" and name == "amin":
            apply_gesture(c, "point_door", lt, amp=0.5)
            c.head_tilt = 6
        if pose.get("phone"):
            c.head_tilt = 10
        # prop grip hands: target + kind (grip asserted same side as prop)
        near = "right" if c.flip else "left"
        if pose.get("bag"):
            c.hand_kind[near] = "grip"
            c.hand_target[near] = (c.x + (-0.30 if not c.flip else 0.30) * c.h,
                                   c.ground - 0.42 * c.h)
        if pose.get("rubbish"):
            side = "right" if not c.flip else "left"
            c.hand_kind[side] = "grip"
            if side not in c.hand_target:
                c.hand_target[side] = (c.x + (0.30 if not c.flip else -0.30) * c.h,
                                       c.ground - 0.32 * c.h)
        if pose.get("crate"):
            side = "right" if not c.flip else "left"
            c.hand_kind[side] = "grip"
            c.hand_target[side] = (c.x + (0.34 if not c.flip else -0.34) * c.h,
                                   c.ground - 0.26 * c.h)
        if pose.get("drawer"):
            for side, dx in (("left", -0.34), ("right", 0.34)):
                c.hand_kind[side] = "grip"
                c.hand_target[side] = (c.x + dx * c.h, c.ground - 0.40 * c.h)
        if pose.get("tea") and name == speaker:
            pass  # gesture already offers
        elif pose.get("tea"):
            c.hand_kind[near] = "grip"
            c.hand_target[near] = (c.x + (-0.24 if not c.flip else 0.24) * c.h,
                                   c.ground - 0.30 * c.h - c.sitting*0.16*c.h)
    # chairs / cat set dressing for cafe beats
    d = ImageDraw.Draw(frame)
    if b["shot"] == "cafe_med":
        n_chairs = 3 if b["action"] in ("montage_chairs", "final_sticker") else 2
        if b["action"] == "montage_chairs":
            n_chairs = 1 + int(clamp01(lt / dur) * 2.99)
        for i in range(n_chairs):
            cxp, gyp = plate_to_frame((300 + i*230, 1560), view)
            draw_chair(d, cxp, gyp, 560 * sc)
    # draw characters back-to-front by ground y
    order = sorted(chars.items(), key=lambda kv: kv[1][0].ground)
    for name, (c, pose, *_ ) in order:
        c.draw(frame)
    # props anchored to grips + occlusion redraw
    d = ImageDraw.Draw(frame)
    for name, (c, pose, *_ ) in order:
        near = "right" if c.flip else "left"
        far = "left" if c.flip else "right"
        if pose.get("bag"):
            gp = c.grip_pos(near)
            draw_prop(frame, "bag", gp, 0.34 * c.h / 730,
                      angle=math.sin(t*2.1)*3)
            redraw_grip_hand(frame, c, near)
        if pose.get("bag_down"):
            draw_prop(frame, "bag", (c.x - 0.34*c.h, c.ground - 0.34*c.h),
                      0.34 * c.h / 730)
        if pose.get("rubbish"):
            side = far
            gp = c.grip_pos(side)
            draw_rubbish_bag(ImageDraw.Draw(frame), gp[0], gp[1], c.h)
            redraw_grip_hand(frame, c, side)
        if pose.get("rubbish_down"):
            draw_rubbish_bag(ImageDraw.Draw(frame), c.x + 0.36*c.h,
                             c.ground - 0.27*c.h, c.h)
        if pose.get("crate"):
            side = far
            gp = c.grip_pos(side)
            attach = "grip_right" if side == "right" else "grip_left"
            draw_prop_at_grip(frame, "crate", attach, gp, 0.46 * c.h / 708)
            redraw_grip_hand(frame, c, side)
        if pose.get("drawer"):
            draw_drawer(ImageDraw.Draw(frame), c.x, c.ground - 0.42*c.h, c.h)
            redraw_grip_hand(frame, c, "left"); redraw_grip_hand(frame, c, "right")
            draw_cat(ImageDraw.Draw(frame), c.x + 0.52*c.h, c.ground,
                     0.55*c.h, t, eye_open=0)
        if pose.get("env"):
            gp = c.grip_pos(far)
            draw_envelope(ImageDraw.Draw(frame), c.x + (0.30 if not c.flip else -0.30)*c.h,
                          c.ground - 0.48*c.h, c.h)
        if pose.get("notebook"):
            draw_notebook(ImageDraw.Draw(frame),
                          c.x + (-0.24 if not c.flip else 0.24)*c.h,
                          c.ground - 0.40*c.h - c.sitting*0.1*c.h, c.h)
        if pose.get("tea"):
            side = near
            gp = c.grip_pos(side)
            if gp is not None:
                draw_tea(ImageDraw.Draw(frame), gp[0], gp[1] - 0.05*c.h, c.h)
                redraw_grip_hand(frame, c, side)
        if pose.get("key"):
            gp = c.grip_pos(near)
            if gp is not None:
                draw_key(ImageDraw.Draw(frame), gp[0], gp[1] - 0.06*c.h,
                         0.20*c.h, angle=-70)
                redraw_grip_hand(frame, c, near)
        if pose.get("phone"):
            gp = c.grip_pos(near)
            if gp is not None:
                dd = ImageDraw.Draw(frame)
                dd.rounded_rectangle([gp[0]-0.05*c.h, gp[1]-0.16*c.h,
                                      gp[0]+0.05*c.h, gp[1]+0.02*c.h],
                                     radius=int(0.015*c.h), fill=(40,42,52,255),
                                     outline=OUTL+(255,), width=4)
                dd.rectangle([gp[0]-0.038*c.h, gp[1]-0.145*c.h,
                              gp[0]+0.038*c.h, gp[1]-0.01*c.h],
                             fill=(170, 210, 235, 255))
    # montage extras
    d = ImageDraw.Draw(frame)
    if b["action"] == "montage_brooms":
        hx, hg = plate_to_frame((890, 1500), view)
        for i in range(4):
            fall = ease(clamp01((lt - 0.9 - i*0.08) / 0.4))
            bx = hx + 130*sc + i*55*sc
            ang = fall * 55
            x2 = bx + math.sin(math.radians(ang)) * 300*sc
            y2 = hg - math.cos(math.radians(ang)) * 300*sc
            d.line([bx, hg, x2, y2], fill=(150, 110, 60, 255), width=int(10*sc))
            d.polygon([(x2-26*sc, y2), (x2+26*sc, y2), (x2, y2-70*sc)],
                      fill=(210, 180, 90, 255), outline=OUTL+(255,), width=3)
    if b["action"] == "montage_mail":
        mx, mg = plate_to_frame((760, 1500), view)
        d.rounded_rectangle([mx-70*sc, mg-430*sc, mx+70*sc, mg], radius=int(12*sc),
                            fill=(70, 110, 150, 255), outline=OUTL+(255,), width=5)
        slide = ease(clamp01((lt-0.7)/0.6))
        for i in range(4):
            ly = mg - 380*sc + slide*(120+i*36)*sc
            d.rectangle([mx-52*sc, ly, mx+52*sc, ly+30*sc],
                        fill=(245, 240, 225, 255), outline=OUTL+(255,), width=3)
    if b["action"] == "montage_pigeon":
        px = 700*sc + math.sin(t*1.3)*20
        py = 420*sc
        d.ellipse([px-46*sc, py-30*sc, px+46*sc, py+30*sc],
                  fill=(150, 155, 170, 255), outline=OUTL+(255,), width=4)
        d.ellipse([px+28*sc, py-52*sc, px+72*sc, py-12*sc],
                  fill=(120, 130, 155, 255), outline=OUTL+(255,), width=4)
        d.polygon([(px+70*sc, py-34*sc), (px+92*sc, py-28*sc), (px+70*sc, py-22*sc)],
                  fill=(230, 160, 60, 255))
    if b["action"] == "final_sticker":
        # souad sticks label on amin cap (drawn label + text)
        if "amin" in chars:
            c = chars["amin"][0]
            lx, ly = c.x, c.ground - 0.76*c.h
            if lt > 0.5:
                dd = ImageDraw.Draw(frame)
                dd.rounded_rectangle([lx-0.17*c.h, ly-0.05*c.h,
                                      lx+0.17*c.h, ly+0.05*c.h], radius=10,
                                     fill=(250, 246, 230, 255),
                                     outline=OUTL+(255,), width=4)
                fnt = ImageFont.truetype(FONT, max(18, int(0.052*c.h)))
                dd.text((lx, ly), "المفتاح الاحتياطي", font=fnt,
                        fill=(40, 30, 20, 255), anchor="mm",
                        direction="rtl", language="ar")
            draw_cat(ImageDraw.Draw(frame), c.x + 0.55*c.h, c.ground,
                     0.55*c.h, t, eye_open=1 if lt < 2.4 else 0)
    # caption
    cap = b["caption"]
    if cap is None and b["line"] and lt < line_dur(b["line"]) + 0.15:
        cap = LINE[b["line"]][2].replace("…", "...")
    if cap:
        draw_caption(frame, cap)
    return frame

# ---------- audio mix ----------
def build_audio(beats, path):
    tl, total = timeline(beats)
    buf = AU.ambience(total + 0.5)
    music_spans = []
    for (t0, t1, b) in tl:
        if b["line"]:
            spk = LINE[b["line"]][1]
            raw = subprocess.check_output(
                ["ffmpeg", "-v", "error", "-i", str(stem_path(b["line"], spk)),
                 "-af", f"atempo={1/TIME_SCALE:.4f}", "-ac", "1", "-ar", str(AU.SR), "-f", "s16le", "-"])
            a = np.frombuffer(raw, np.int16).astype(float) / 32768
            AU.mix_into(buf, a, t0, gain=0.95)
        for off, name in b["sfx"]:
            AU.mix_into(buf, AU.sfx(name), t0 + off, gain=0.8)
        if b["music"]:
            music_spans.append((t0, t1))
    if music_spans:
        m0 = music_spans[0][0]; m1 = music_spans[-1][1]
        AU.mix_into(buf, AU.montage_music(m1 - m0), m0, gain=0.55)
    buf = np.clip(buf, -0.98, 0.98)
    stereo = np.stack([buf, buf], axis=1)
    pcm = (stereo * 32767).astype(np.int16)
    with open(path, "wb") as f:
        f.write(pcm.tobytes())
    return total

def write_srt(beats, path):
    tl, _ = timeline(beats)
    def ts(s):
        h, m = int(s//3600), int(s % 3600 // 60); sec = s % 60
        return f"{h:02d}:{m:02d}:{sec:06.3f}".replace(".", ",")
    out, n = [], 1
    for (t0, t1, b) in tl:
        if b["line"]:
            out.append(f"{n}\n{ts(t0)} --> {ts(t0 + line_dur(b['line']))}\n"
                       f"{LINE[b['line']][2]}\n"); n += 1
    Path(path).write_text("\n".join(out), encoding="utf-8")

# ---------- parallel render ----------
def _render_chunk(args):
    beats, f0, f1, seg_path = args
    tl, total = timeline(beats)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
         "-pix_fmt", "yuv420p", seg_path], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        frame = render_frame(tl, fi / FPS)
        try:
            proc.stdin.write(frame.convert("RGB").tobytes())
        except BrokenPipeError:
            raise RuntimeError(f"ffmpeg died at frame {fi}")
    proc.stdin.close(); proc.wait()
    return seg_path

def render_video(beats, name, workers=2):
    tl, total = timeline(beats)
    nframes = int(total * FPS)
    print(f"{name}: {total:.1f}s {nframes} frames", flush=True)
    segdir = OUT / f"seg-{name}"; segdir.mkdir(exist_ok=True)
    bounds = [(i * nframes // workers, (i+1) * nframes // workers)
              for i in range(workers)]
    args = [(beats, a, b, str(segdir / f"seg{i}.mp4"))
            for i, (a, b) in enumerate(bounds)]
    from multiprocessing import Pool
    with Pool(workers) as pool:
        segs = pool.map(_render_chunk, args)
    concat = segdir / "concat.txt"
    concat.write_text("".join(f"file '{Path(s).name}'\n" for s in segs))
    silent = OUT / f"{name}-silent.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", str(concat), "-c", "copy", str(silent)], check=True)
    raw_audio = OUT / f"{name}-audio.raw"
    build_audio(beats, raw_audio)
    master = OUT / f"{name}-1080x1920.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(silent),
                    "-f", "s16le", "-ar", str(AU.SR), "-ac", "2",
                    "-i", str(raw_audio),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-shortest", str(master)], check=True)
    light = OUT / f"{name}-720x1280.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(master),
                    "-vf", "scale=720:1280", "-c:v", "libx264", "-preset",
                    "medium", "-crf", "24", "-c:a", "aac", "-b:a", "96k",
                    str(light)], check=True)
    write_srt(beats, OUT / f"{name}.srt")
    print(f"done {master} {light}", flush=True)
    return master, light, total

# ---------- Phase C: representative scenes compilation 30-45s ----------
def phase_c_beats():
    beats = [B(dur=1.6, title=("الحومة", "مشاهد من الحلقة الثانية"), gap=0)]
    # conversation + listening (Souad/Amin exchange)
    beats += [EP2[6], EP2[7], EP2[8], EP2[9], EP2[10], EP2[11]]
    beats.append(B(dur=1.0, title=("الحومة", "الدرج والمفاتح"), gap=0))
    # physical object: Hassan crate free hand + drawer grip
    beats += [EP2[20], EP2[24], EP2[25]]
    beats.append(B(dur=1.0, title=("الحومة", "المشي والالتفات"), gap=0))
    # walk / turn / spatial: Souad entrance walk + Taher entrance
    beats += [EP2[6], EP2[28]]
    beats.append(B(dur=1.0, title=("الحومة", "اللحظة الهادئة"), gap=0))
    # emotional subtle
    beats += [EP2[48], EP2[49]]
    beats.append(B(dur=1.0, title=("الحومة", "الجingle"), gap=0))
    # entertaining payoff mini
    beats += [EP2[51], EP2[55], EP2[56]]
    return beats

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "ep2"
    if mode == "ep2":
        render_video(EP2, "ep2")
    elif mode == "phasec":
        render_video(phase_c_beats(), "phasec")
    elif mode == "timing":
        for name, beats in (("ep2", EP2), ("phasec", phase_c_beats())):
            tl, total = timeline(beats)
            print(name, round(total, 1), "s", len(beats), "beats")
            for t0, t1, b in tl:
                print(f"  {t0:6.1f}-{t1:6.1f} {b['line'] or b['action'] or b['title']}")
    elif mode == "chunk":
        # chunk ep2|phasec f0 f1 segpath  (foreground, survives session limits)
        beats = EP2 if sys.argv[2] == "ep2" else phase_c_beats()
        _render_chunk((beats, int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]))
        print("chunk done", sys.argv[3], sys.argv[4])
    elif mode == "assemble":
        beats = EP2 if sys.argv[2] == "ep2" else phase_c_beats()
        name = sys.argv[2]; segs = sys.argv[3:]
        segdir = OUT / f"seg-{name}"; segdir.mkdir(exist_ok=True)
        concat = segdir / "concat.txt"
        concat.write_text("".join(f"file '{Path(x).resolve()}'\n" for x in segs))
        silent = OUT / f"{name}-silent.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", str(concat), "-c", "copy", str(silent)], check=True)
        raw_audio = OUT / f"{name}-audio.raw"
        total = build_audio(beats, raw_audio)
        master = OUT / f"{name}-1080x1920.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(silent),
                        "-f", "s16le", "-ar", str(AU.SR), "-ac", "2",
                        "-i", str(raw_audio), "-c:v", "copy", "-c:a", "aac",
                        "-b:a", "160k", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-shortest", str(master)], check=True)
        light = OUT / f"{name}-720x1280.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(master),
                        "-vf", "scale=720:1280", "-c:v", "libx264", "-preset",
                        "veryfast", "-crf", "24", "-c:a", "aac", "-b:a", "96k",
                        str(light)], check=True)
        write_srt(beats, OUT / f"{name}.srt")
        print("assembled", master, light, round(total, 1))
    elif mode == "stills":
        tl, total = timeline(EP2)
        times = [float(x) for x in sys.argv[2:]] or [1, 8, 20, 35, 50, 65, 80, 95, 110, 125]
        for t in times:
            render_frame(tl, t).convert("RGB").save(
                HERE / "stills" / f"ep2-{t:06.1f}.jpg", quality=88)
            print("still", t)
