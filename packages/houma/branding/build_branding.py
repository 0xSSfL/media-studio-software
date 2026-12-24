#!/usr/bin/env python3
"""Render Houma identity sheet + EP2 thumbnail concepts from existing approved assets.
No new character art: heads/bodies come from ../assets-v2, backgrounds from ../environments.
G0: local Pillow only, no generation, no publishing.
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from pathlib import Path
import math

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent
THUMB = OUT / "thumbnails"
THUMB.mkdir(exist_ok=True)

INK = (58, 36, 24)
CREAM = (255, 243, 220)
RED = (199, 38, 52)
TEAL = (0, 150, 143)
MAGENTA = (190, 24, 88)
MUSTARD = (240, 169, 0)
ORANGE = (242, 116, 18)
NAVY = (38, 52, 70)
GREEN = (35, 165, 70)
DOOR = (31, 105, 117)

DISPLAY = "/usr/share/fonts/truetype/noto/NotoKufiArabic-Black.ttf"
DISPLAY2 = "/usr/share/fonts/truetype/noto/NotoKufiArabic-ExtraBold.ttf"
SANS_AR = "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"
THUMB_FONT = "/usr/share/fonts/truetype/noto/NotoSansArabic-Black.ttf"
LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def font(path, size):
    return ImageFont.truetype(path, size)

def cover(path, w, h, focus_y=0.42):
    im = Image.open(path).convert("RGB")
    scale = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    x = (im.width - w) // 2
    y = int((im.height - h) * focus_y)
    return im.crop((x, y, x + w, y + h))

def paste_h(base, path, cx, bottom, height):
    im = Image.open(path).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)
    w = round(im.width * height / im.height)
    im = im.resize((w, height), Image.LANCZOS)
    # soft contact shadow
    sh = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.ellipse([cx - w * 0.34, bottom - 22, cx + w * 0.34, bottom + 8], fill=(40, 20, 10, 95))
    base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    base.alpha_composite(im, (round(cx - w / 2), round(bottom - height)))
    return w

def ar_layer(text, size, fill, stroke=None, sw=0, path=DISPLAY):
    """Render Arabic on an oversized layer and crop to ink (Kufi metrics overflow anchors)."""
    layer = Image.new("RGBA", (2400, 900), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((1200, 450), text, font=font(path, size), fill=fill + (255,), anchor="mm",
           stroke_width=sw, stroke_fill=(stroke + (255,)) if stroke else None,
           direction="rtl", language="ar")
    return layer.crop(layer.getbbox())

def ar_text(base, xy, text, size, fill=CREAM, stroke=INK, sw=0, anchor="mm", path=DISPLAY):
    layer = ar_layer(text, size, fill, stroke, sw, path)
    base.alpha_composite(layer, (round(xy[0] - layer.width / 2), round(xy[1] - layer.height / 2)))
    return layer.size

def text_pill(base, cx, cy, text, size, bg, fg=CREAM):
    layer = ar_layer(text, size, fg, path=THUMB_FONT)
    tw, th = layer.size
    pad_x, pad_y = 46, 30
    box = [cx - tw / 2 - pad_x, cy - th / 2 - pad_y, cx + tw / 2 + pad_x, cy + th / 2 + pad_y]
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([box[0] + 8, box[1] + 10, box[2] + 8, box[3] + 10], 42, fill=(40, 20, 10, 160))
    d.rounded_rectangle(box, 42, fill=bg + (255,), outline=INK + (255,), width=7)
    base.alpha_composite(layer, (round(cx - tw / 2), round(cy - th / 2)))
    return box

def draw_key(d, cx, cy, scale=1.0, angle=0, color=(255, 201, 40)):
    # simple flat key glyph (thumbnail prop symbol; the story's keys are real)
    pts = []
    for x, y in [(-70, 0), (55, 0), (55, 34), (88, 34), (88, 66), (118, 66), (118, 0)]:
        xr = (x * math.cos(angle) - y * math.sin(angle)) * scale + cx
        yr = (x * math.sin(angle) + y * math.cos(angle)) * scale + cy
        pts.append((xr, yr))
    d.line(pts, fill=INK, width=max(6, int(26 * scale)), joint="curve")
    d.line(pts, fill=color, width=max(4, int(17 * scale)), joint="curve")
    r = 52 * scale
    kx = cx - 105 * scale * math.cos(angle)
    ky = cy - 105 * scale * math.sin(angle)
    d.ellipse([kx - r, ky - r, kx + r, ky + r], outline=INK, width=max(6, int(24 * scale)))
    d.ellipse([kx - r, ky - r, kx + r, ky + r], outline=color, width=max(4, int(15 * scale)))

def bg_plate(name, focus_y=0.42, darken=0.82):
    im = cover(ROOT / "environments/plates" / name, 1280, 720, focus_y)
    im = ImageEnhance.Brightness(im).enhance(darken)
    im = ImageEnhance.Color(im).enhance(0.92)
    return im.convert("RGBA")

A = ROOT / "assets-v2"

# ---------- Concept A: تسد عليا! (recommended) ----------
im = bg_plate("03-apartment-entrance-day.webp", 0.40, 0.86)
paste_h(im, A / "amin/head-shocked.png", 330, 735, 640)
paste_h(im, A / "souad/head-suspicious.png", 1015, 470, 360)
paste_h(im, A / "hassan/head-happy.png", 1015, 760, 340)
text_pill(im, 640, 112, "تسد عليا!", 118, RED)
im.convert("RGB").save(THUMB / "ep2-a-tsed-alaya-1280x720.png")

# ---------- Concept B: المفاتح كاملين! ----------
im = Image.new("RGBA", (1280, 720), DOOR + (255,))
d = ImageDraw.Draw(im)
# drawer panel
d.rounded_rectangle([470, 250, 1240, 690], 36, fill=(122, 74, 38, 255), outline=INK + (255,), width=8)
d.rounded_rectangle([505, 285, 1205, 655], 28, fill=(88, 50, 26, 255))
for i, (kx, ky, ang) in enumerate([(650, 390, .4), (850, 360, -.3), (1040, 400, .9),
                                   (700, 540, -.7), (920, 530, .2), (1100, 560, -.5)]):
    draw_key(d, kx, ky, 0.85, ang, (255, 201, 40) if i % 2 == 0 else (220, 225, 230))
paste_h(im, A / "amin/head-sad.png", 245, 745, 610)
paste_h(im, A / "hassan/head-happy.png", 1085, 330, 300)
text_pill(im, 640, 112, "المفاتح كاملين!", 104, ORANGE)
im.convert("RGB").save(THUMB / "ep2-b-lmfateh-kamlin-1280x720.png")

# ---------- Concept C: عاوتاني؟! ----------
im = bg_plate("01-street-hanout-wide-day.webp", 0.36, 0.84)
paste_h(im, A / "souad/head-suspicious.png", 360, 740, 650)
paste_h(im, A / "amin/head-sad.png", 855, 560, 430)
paste_h(im, A / "taher/head-suspicious.png", 1120, 780, 420)
text_pill(im, 640, 112, "عاوتاني؟!", 124, MAGENTA)
im.convert("RGB").save(THUMB / "ep2-c-awtani-1280x720.png")

# ---------- Mobile-size proof sheet (each thumb at 320x180, actual feed size) ----------
names = ["ep2-a-tsed-alaya-1280x720.png", "ep2-b-lmfateh-kamlin-1280x720.png",
         "ep2-c-awtani-1280x720.png"]
sheet = Image.new("RGB", (320 * 3 + 40, 180 + 64), (24, 24, 28))
d = ImageDraw.Draw(sheet)
for i, n in enumerate(names):
    t = Image.open(THUMB / n).resize((320, 180), Image.LANCZOS)
    x = 10 + i * 330
    sheet.paste(t, (x, 44))
    d.text((x + 4, 12), f"{'ABC'[i]}  320x180", font=font(LATIN, 22), fill=(255, 255, 255))
sheet.save(THUMB / "ep2-mobile-proof-320.png")

# ---------- Identity sheet ----------
W, H = 1600, 1000
im = Image.new("RGBA", (W, H), CREAM + (255,))
d = ImageDraw.Draw(im)
# primary lockup (cream)
ar_text(im, (430, 215), "الحومة", 190, fill=INK, stroke=CREAM, sw=0)
for i, c in enumerate([RED, MAGENTA, ORANGE, GREEN]):
    cx = 640 - i * 105  # RTL order: Amin, Souad, Hassan, Taher
    d.ellipse([cx - 34, 352, cx + 34, 420], fill=c + (255,), outline=INK + (255,), width=6)
d.text((430, 478), "H O U M A", font=font(LATIN, 44), fill=DOOR, anchor="mm")
# reversed lockup (door teal)
d.rounded_rectangle([880, 60, 1540, 610], 40, fill=DOOR + (255,))
ar_text(im, (1210, 250), "الحومة", 165, fill=CREAM, stroke=DOOR, sw=0)
for i, c in enumerate([RED, MAGENTA, ORANGE, GREEN]):
    cx = 1395 - i * 95
    d.ellipse([cx - 30, 375, cx + 30, 435], fill=c + (255,), outline=CREAM + (255,), width=5)
d.text((1210, 505), "H O U M A", font=font(LATIN, 40), fill=CREAM, anchor="mm")
# avatar: four heads quadrant
av = Image.new("RGBA", (440, 440), CREAM + (255,))
for i, (who, expr) in enumerate([("amin", "happy"), ("souad", "neutral"),
                                 ("hassan", "happy"), ("taher", "neutral")]):
    cell = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    paste_h(cell, A / who / f"head-{expr}.png", 110, 228, 215)
    av.alpha_composite(cell, ((i % 2) * 220, (i // 2) * 220))
mask = Image.new("L", (440, 440), 0)
ImageDraw.Draw(mask).ellipse([0, 0, 440, 440], fill=255)
im.paste(av, (90, 620 - 90), mask)
d.ellipse([90, 530, 530, 970], outline=INK + (255,), width=7)
d.text((310, 985), "", font=font(LATIN, 20), fill=INK, anchor="mm")
# palette swatches
palette = [("Amin red", RED), ("Amin teal", TEAL), ("Souad magenta", MAGENTA),
           ("Souad mustard", MUSTARD), ("Hassan orange", ORANGE), ("Hassan navy", NAVY),
           ("Taher green", GREEN), ("Door teal", DOOR), ("Ink", INK), ("Cream", (238, 220, 190))]
x0, y0 = 600, 665
for i, (label, c) in enumerate(palette):
    x = x0 + (i % 5) * 190
    y = y0 + (i // 5) * 160
    d.rounded_rectangle([x, y, x + 160, y + 92], 18, fill=c + (255,), outline=INK + (255,), width=4)
    d.text((x + 80, y + 122), label, font=font(LATIN, 21), fill=INK, anchor="mm")
    d.text((x + 80, y + 46), "#%02X%02X%02X" % c, font=font(LATIN, 22),
           fill=CREAM if c != (238, 220, 190) and c != MUSTARD else INK, anchor="mm")
im.convert("RGB").save(OUT / "identity-sheet.png")

# avatar standalone (1024) + small-size proof
big = av.resize((1024, 1024), Image.LANCZOS)
big.convert("RGB").save(OUT / "avatar-1024.png")
proof = Image.new("RGB", (520, 180), (24, 24, 28))
for i, s in enumerate([128, 98, 64, 40]):
    proof.paste(av.resize((s, s), Image.LANCZOS).convert("RGB"), (20 + i * 140, 25))
    ImageDraw.Draw(proof).text((20 + i * 140, 158), f"{s}px", font=font(LATIN, 18), fill=(255, 255, 255))
proof.save(OUT / "avatar-small-proof.png")
print("done:", sorted(p.name for p in THUMB.iterdir()))
