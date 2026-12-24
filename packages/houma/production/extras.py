#!/usr/bin/env python3
"""Thumbnails (3 concepts) + before/after comparison (same cast).
Baseline = ../baseline/ (old renderer proof/episode)."""
import subprocess, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from renderer import (Char, camera_frame, plate_to_frame, plate_scale,
                      draw_prop, redraw_grip_hand, draw_key, W, H, OUTL)
from episode import render_frame, timeline, EP2, draw_drawer, draw_cat, FONT

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"; OUT.mkdir(exist_ok=True)
BASE = HERE.parent / "baseline"

def big_text(frame, text, y=240, size=150, color=(255, 214, 64)):
    d = ImageDraw.Draw(frame)
    font = ImageFont.truetype(FONT, size)
    for dx, dy in [(6,6),(-6,6),(6,-6),(-6,-6),(0,8),(0,-8)]:
        d.text((W/2+dx, y+dy), text, font=font, fill=(30,18,10,255),
               anchor="mm", direction="rtl", language="ar")
    d.text((W/2, y), text, font=font, fill=color+(255,),
           anchor="mm", direction="rtl", language="ar")

def thumb1():
    frame, view = camera_frame("03-apartment-entrance-morning.webp", (576, 1180, 1.05))
    sc = plate_scale(view)
    def P(x, y): return plate_to_frame((x, y), view)
    amin = Char("amin", *P(430, 1720), 760*sc)
    amin.expr = "shocked"; amin.mouth_expr = "shocked"; amin.speaking = True
    amin.mouth_open = 0.9
    amin.hand_target["left"] = (amin.x-0.36*amin.h, amin.ground-0.88*amin.h)
    amin.hand_target["right"] = (amin.x+0.36*amin.h, amin.ground-0.88*amin.h)
    souad = Char("souad", *P(800, 1700), 680*sc, flip=True)
    souad.expr = "suspicious"; souad.hand_kind["right"] = "grip"
    souad.hand_target["right"] = (souad.x-0.34*souad.h, souad.ground-0.72*souad.h)
    hassan = Char("hassan", *P(170, 1640), 610*sc)
    hassan.expr = "happy"; hassan.mouth_expr = "happy"
    hassan.hand_kind["left"] = "grip"
    hassan.hand_target["left"] = (hassan.x-0.30*hassan.h, hassan.ground-0.70*hassan.h)
    taher = Char("taher", *P(1000, 1640), 640*sc, flip=True)
    taher.expr = "neutral"; taher.hand_kind["right"] = "grip"
    taher.hand_target["right"] = (taher.x-0.30*taher.h, taher.ground-0.74*taher.h)
    for c in (hassan, taher, souad, amin):
        c.draw(frame)
    d = ImageDraw.Draw(frame)
    for c, side in ((souad, "right"), (hassan, "left"), (taher, "right")):
        gp = c.grip_pos(side)
        draw_key(d, gp[0], gp[1]-0.08*c.h, 0.24*c.h, angle=-75)
        redraw_grip_hand(frame, c, side)
    big_text(frame, "تسد عليا!", y=230, size=165)
    return frame

def thumb2():
    frame = Image.new("RGBA", (W, H), (122, 82, 48, 255))
    d = ImageDraw.Draw(frame)
    for i in range(6):
        d.line([0, i*340+40, W, i*340+40], fill=(100, 66, 38, 255), width=6)
    draw_drawer(d, 540, 1320, 1500)
    d = ImageDraw.Draw(frame)
    d.ellipse([640, 1040, 900, 1300], outline=(220, 40, 40, 255), width=16)
    amin = Char("amin", 320, 980, 700)
    amin.expr = "shocked"; amin.mouth_expr = "shocked"; amin.speaking = True
    amin.mouth_open = 0.85; amin.head_tilt = -6
    amin.hand_target["left"] = (amin.x-0.34*amin.h, amin.ground-0.80*amin.h)
    amin.draw(frame, shadow=False)
    draw_cat(ImageDraw.Draw(frame), 880, 980, 460, 0.5, eye_open=1)
    big_text(frame, "40 مفتاح؟!", y=250, size=170)
    return frame

def thumb3():
    frame, view = camera_frame("03-apartment-entrance-morning.webp", (540, 1120, 1.30))
    sc = plate_scale(view)
    def P(x, y): return plate_to_frame((x, y), view)
    souad = Char("souad", *P(760, 1550), 620*sc, flip=True)
    souad.expr = "suspicious"; souad.head_turn = -0.8
    amin = Char("amin", *P(380, 1580), 700*sc)
    amin.expr = "shocked"; amin.mouth_expr = "shocked"; amin.speaking = True
    amin.mouth_open = 0.7; amin.cap_off = True; amin.head_tilt = 8
    amin.hand_target["left"] = (amin.x-0.36*amin.h, amin.ground-0.78*amin.h)
    amin.hand_target["right"] = (amin.x+0.34*amin.h, amin.ground-0.42*amin.h)
    souad.draw(frame); amin.draw(frame)
    d = ImageDraw.Draw(frame)
    # cap in raised hand + key mid-fall
    from renderer import part_img, paste_part
    cap_full = part_img("amin", "accessory-cap-red")
    bb = cap_full.getbbox(); cap = cap_full.crop(bb)
    paste_part(frame, cap, (cap.width/2, cap.height/2),
               (amin.x-0.30*amin.h, amin.ground-0.92*amin.h), 0.8, -18)
    d = ImageDraw.Draw(frame)
    draw_key(d, amin.x+0.28*amin.h, amin.ground-0.80*amin.h, 190, angle=65)
    for i in range(3):
        d.line([amin.x+0.10*amin.h-30+i*30, amin.ground-1.02*amin.h,
                amin.x+0.10*amin.h-30+i*30, amin.ground-0.96*amin.h],
               fill=(255, 214, 64, 255), width=8)
    big_text(frame, "المفتاح فين؟", y=230, size=155)
    return frame

def thumbnails():
    thumbs = [thumb1(), thumb2(), thumb3()]
    names = ["thumb1-tsed-aliya", "thumb2-40-meftah", "thumb3-meftah-fin"]
    for fr, n in zip(thumbs, names):
        fr.convert("RGB").save(OUT / f"{n}-1080x1920.jpg", quality=92)
    # mobile-size preview sheet (each ~270px wide as on phone feed)
    sheet = Image.new("RGB", (3*280+20, 520), (24, 18, 14))
    for i, fr in enumerate(thumbs):
        sheet.paste(fr.convert("RGB").resize((270, 480)), (10+i*280, 10))
    sheet.save(OUT / "thumbnails-mobile-sheet.jpg", quality=90)
    print("thumbnails done")

# ---------- before / after ----------
PAIRS = [  # (baseline_file, baseline_t, v2_t, label_ar, label_en)
    ("scene-25s-720x1280.mp4", 10.5, 19, "اليد كتشد الصاك", "bag grip on handle"),
    ("episode-100s-720x1280.mp4", 37.3, 46, "حسن حر بلا صندوق ملصق", "Hassan free arms, crate detachable"),
    ("episode-100s-720x1280.mp4", 45.4, 63, "بلا عربة مكررة، باب حقيقي", "clean plate, real doorway, no duplicate cart"),
    ("scene-25s-720x1280.mp4", 13.9, 26, "وجوه واضحة، مستمع حي", "heads at cast resolution, listener life"),
    ("episode-100s-720x1280.mp4", 62.1, 90, "ظل في بلاصتو", "contact shadow lower-left"),
    ("episode-100s-720x1280.mp4", 85.4, 134, "تواصل بالعينين", "eye-lines, blink, head turn"),
]

def extract(video, t, dst):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i",
                    str(video), "-frames:v", "1", str(dst)], check=True)

def comparison():
    tl, _ = timeline(EP2)
    tmp = OUT / "cmp-tmp"; tmp.mkdir(exist_ok=True)
    frames = []
    for i, (bf, bt, vt, lab_ar, lab_en) in enumerate(PAIRS):
        old_p = tmp / f"old{i}.jpg"
        extract(BASE / bf, bt, old_p)
        old = Image.open(old_p).convert("RGB").resize((540, 960))
        new = render_frame(tl, vt).convert("RGB").resize((540, 960))
        comp = Image.new("RGB", (W, H), (20, 14, 10))
        comp.paste(old, (0, 120)); comp.paste(new, (540, 120))
        d = ImageDraw.Draw(comp)
        f1 = ImageFont.truetype(FONT, 54); f2 = ImageFont.truetype(FONT, 36)
        d.text((270, 60), "قبل", font=f1, fill=(255, 150, 130), anchor="mm",
               direction="rtl", language="ar")
        d.text((810, 60), "بعد", font=f1, fill=(150, 255, 170), anchor="mm",
               direction="rtl", language="ar")
        d.text((W/2, 1130), lab_ar, font=f1, fill=(255, 240, 214), anchor="mm",
               direction="rtl", language="ar")
        zoom = render_frame(tl, vt).convert("RGB").crop((240, 700, 840, 1300)).resize((660, 660))
        comp.paste(zoom, (210, 1200))
        d = ImageDraw.Draw(comp)
        d.rectangle([210, 1200, 870, 1860], outline=(255, 214, 64), width=5)
        d.text((W/2, 1895), lab_en, font=f2, fill=(220, 205, 180), anchor="mm")
        p = tmp / f"pair{i}.jpg"; comp.save(p, quality=90); frames.append(p)
    sheet = Image.new("RGB", (3*360, 2*640), (20, 14, 10))
    for i, p in enumerate(frames):
        sheet.paste(Image.open(p).resize((360, 640)), ((i % 3)*360, (i//3)*640))
    sheet.save(OUT / "before-after-sheet.jpg", quality=90)
    # video: 3s per pair, crossfade-ish hard cuts, silent + ambience bed
    listf = tmp / "list.txt"
    listf.write_text("".join(f"file '{p.name}'\nduration 3\n" for p in frames)
                     + f"file '{frames[-1].name}'\n")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                    "-i", str(listf), "-vf", "fps=30,format=yuv420p",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    str(OUT / "before-after-1080x1920.mp4")], check=True)
    print("comparison done")

if __name__ == "__main__":
    thumbnails(); comparison()
