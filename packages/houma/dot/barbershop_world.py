#!/usr/bin/env python3
"""Houma — NEW Moroccan barbershop (الطابور ديال الحلاق), procedural editable Blender set.

One-command reproduction (Blender 4.2.8 portable, Cycles CPU):
  $BLENDER_BIN -b -P barbershop_world.py -- wide medium close portrait portrait_close
Options: --samples=N (default 24, locked <=24; no OIDN) --pct=N (default 100) --out=DIR --no-render (build+save .blend only)
Textures are generated procedurally (PIL, system python3) into maps/ on first run if missing;
force regeneration with:  python3 barbershop_world.py --textures
All geometry/materials/paint are original for Houma. Technique studied from Dot cafe builders
(procedural PIL maps, bevelled boxes/lathes, AgX warm practicals, per-plate cameras + projected
anchors) — the set itself is a new design, not a cafe copy.
"""
import math, os, random, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAPS = HERE / "maps"

# ---------------------------------------------------------------- textures (PIL)
def make_textures():
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    MAPS.mkdir(parents=True, exist_ok=True)
    R = random.Random(20261225)
    def font(sz, ar=False, bold=True):
        paths = (["/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
                  "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"] if ar else
                 ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"])
        for p in paths:
            if Path(p).is_file(): return ImageFont.truetype(p, sz)
        return ImageFont.load_default()
    def atext(d, xy, s, f, fill, anchor="mm"):
        try: d.text(xy, s, font=f, fill=fill, anchor=anchor, direction="rtl", language="ar")
        except Exception: d.text(xy, s, font=f, fill=fill, anchor=anchor)
    def multinoise(w, h, s, scales):
        g = np.random.default_rng(s); out = np.zeros((h, w), dtype=np.float32)
        for cell, amp in scales:
            a = g.normal(128, 45, (max(3, h // cell), max(3, w // cell))).clip(0, 255).astype("u1")
            out += (np.asarray(Image.fromarray(a).resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) - 128) * amp / 45
        return out
    def grain(im, s, v):
        a = np.asarray(im, dtype=np.float32); h, w = a.shape[:2]
        return Image.fromarray(np.uint8(np.clip(a + np.random.default_rng(s).normal(0, v, (h, w, 1)), 0, 255)))
    def plaster(name, base, seed):
        w, h = 1400, 900; n = multinoise(w, h, seed, [(260, 11), (80, 6), (30, 3), (4, 1.6), (1, 1.4)])
        yg, _ = np.mgrid[:h, :w]; shade = 9 * (1 - yg / h) - 5 * yg / h
        rgb = np.stack([base[0] + n * .8 + shade, base[1] + n * .9 + shade, base[2] + n * .85 + shade], -1)
        im = Image.fromarray(np.uint8(rgb.clip(0, 255))); d = ImageDraw.Draw(im, "RGBA")
        for _ in range(9000):
            x, y, le = R.uniform(0, w), R.uniform(0, h), R.uniform(1, 11)
            d.line([(x, y), (x + le, y + R.uniform(-1.6, 1.6))],
                   fill=R.choice([(255, 240, 210, 26), (70, 50, 35, 18), (255, 220, 170, 32)]), width=1)
        for _ in range(70):  # worn patches / scuffs
            cx, cy, sc = R.randrange(w), R.randrange(h), R.uniform(3, 18)
            pts = [(cx + math.cos(j * .68) * sc * R.uniform(.4, 1.3), cy + math.sin(j * .68) * sc * R.uniform(.25, .65)) for j in range(10)]
            d.polygon(pts, fill=(90, 60, 38, R.randrange(12, 34)))
        grain(im, seed + 1, 1.8).save(MAPS / name, quality=93)
    plaster("plaster_cream.jpg", (216, 178, 132), 11)     # warm limewashed ochre-cream
    plaster("plaster_teal.jpg", (52, 96, 92), 23)         # deep barbershop teal
    plaster("plaster_sage.jpg", (128, 142, 112), 37)
    # --- zellige: NEW cobalt/turquoise diamond-star handcut pattern (tileable 512)
    w = h = 512; im = Image.new("RGB", (w, h), "#b49b72"); d = ImageDraw.Draw(im, "RGBA")
    cols = ["#1d5f7a", "#22708a", "#2a8a94", "#17506e", "#31919b", "#1b6a7d"]
    for gy in range(-1, 5):
        for gx in range(-1, 5):
            cx, cy = gx * 128 + (64 if gy % 2 else 0), gy * 128
            d.polygon([(cx, cy - 62), (cx + 62, cy), (cx, cy + 62), (cx - 62, cy)], fill=R.choice(cols), outline="#a68f66", width=3)
            d.polygon([(cx, cy - 40), (cx + 40, cy), (cx, cy + 40), (cx - 40, cy)], fill=R.choice(cols), outline="#c9b183", width=2)
            star = [(cx + (26 if i % 2 == 0 else 12) * math.cos(math.pi * i / 8 + math.pi / 8),
                     cy + (26 if i % 2 == 0 else 12) * math.sin(math.pi * i / 8 + math.pi / 8)) for i in range(16)]
            d.polygon(star, fill="#e8d9ae", outline="#8f7c58", width=2)
            d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill="#b4552d")
            d.line([(cx - 34, cy - 22), (cx - 12, cy - 40)], fill=(255, 250, 225, 150), width=3)  # glaze glint
            for _ in range(26):
                sx, sy = cx + R.randrange(-58, 58), cy + R.randrange(-58, 58)
                d.line([(sx, sy), (sx + 3, sy - 1)], fill=(250, 240, 205, 60))
    grain(im, 5, 2.0).save(MAPS / "zellige.jpg", quality=95)
    # --- floor: Moroccan cement tiles, geometric star in cream/teal/terracotta (tileable)
    w = h = 1024; im = Image.new("RGB", (w, h), "#cbb391"); d = ImageDraw.Draw(im, "RGBA")
    T = 256
    for ty in range(4):
        for tx in range(4):
            x0, y0 = tx * T, ty * T; cx, cy = x0 + T // 2, y0 + T // 2
            tone = R.choice([(203, 179, 145), (196, 170, 134), (210, 186, 150)])
            d.rectangle((x0, y0, x0 + T, y0 + T), fill=tone)
            for k in range(4):
                a = k * math.pi / 2 + math.pi / 4
                px, py = cx + 118 * math.cos(a), cy + 118 * math.sin(a)
                d.polygon([(px, py - 44), (px + 44, py), (px, py + 44), (px - 44, py)], fill="#2c6e6a")
            star = [(cx + (92 if i % 2 == 0 else 44) * math.cos(math.pi * i / 8),
                     cy + (92 if i % 2 == 0 else 44) * math.sin(math.pi * i / 8)) for i in range(16)]
            d.polygon(star, fill="#275e63", outline="#e3d3a8", width=3)
            d.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill="#c8a15e")
            d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill="#a34d2c")
            d.rectangle((x0 + 3, y0 + 3, x0 + T - 3, y0 + T - 3), outline=(96, 78, 58), width=5)
            for _ in range(160):
                sx, sy = x0 + R.randrange(T), y0 + R.randrange(T)
                d.point((sx, sy), fill=(90, 70, 50, 70))
    grain(im, 9, 2.4).save(MAPS / "floor_tiles.jpg", quality=93)
    # --- wood grain
    w, h = 1024, 512; n = multinoise(w, h, 31, [(200, 6), (60, 4), (8, 2)])
    yy, xx = np.mgrid[:h, :w]
    rings = 14 * np.sin((yy + 26 * np.sin(xx / 190.0) + n * 2.2) / 7.5)
    rgb = np.stack([122 + rings + n, 82 + rings * .8 + n * .8, 50 + rings * .55 + n * .6], -1)
    im = Image.fromarray(np.uint8(rgb.clip(0, 255))); d = ImageDraw.Draw(im, "RGBA")
    for _ in range(14):
        cx, cy = R.randrange(w), R.randrange(h)
        for r_ in range(3, 22, 4): d.ellipse((cx - r_ * 2, cy - r_, cx + r_ * 2, cy + r_), outline=(70, 45, 26, 90), width=2)
    grain(im, 3, 1.6).save(MAPS / "wood.jpg", quality=92)
    # --- marble counter
    w, h = 1024, 512; n = multinoise(w, h, 41, [(240, 7), (70, 5), (18, 3)])
    rgb = np.stack([228 + n, 222 + n, 208 + n * .9], -1)
    im = Image.fromarray(np.uint8(rgb.clip(0, 255))); d = ImageDraw.Draw(im, "RGBA")
    for _ in range(26):
        x, y = R.uniform(0, w), R.uniform(0, h); pts = [(x, y)]
        for _ in range(22): x += R.uniform(14, 46); y += R.uniform(-16, 16); pts.append((x, y))
        d.line(pts, fill=R.choice([(150, 148, 140, 110), (178, 164, 138, 90), (120, 122, 118, 80)]), width=R.choice([1, 1, 2]))
    grain(im, 4, 1.2).save(MAPS / "marble.jpg", quality=92)
    # --- rug runner: deep red stripes + diamonds
    w, h = 768, 1536; im = Image.new("RGB", (w, h), "#6b2d22"); d = ImageDraw.Draw(im, "RGBA")
    for i, c in enumerate(["#2c4a52", "#c8a15e", "#93392a", "#e0cda0", "#5d2620"]):
        inset = 14 + i * 17; d.rectangle((inset, inset, w - inset, h - inset), outline=c, width=9)
    for row in range(7):
        cy = 150 + row * 205
        for cx in (w // 2 - 190, w // 2, w // 2 + 190):
            for s, c in [(88, "#c8a15e"), (66, "#2c4a52"), (44, "#e0cda0"), (24, "#a34d2c")]:
                d.polygon([(cx, cy - s), (cx + s * .72, cy), (cx, cy + s), (cx - s * .72, cy)], outline=c, width=6)
    for _ in range(16000):
        x, y = R.randrange(w), R.randrange(h)
        d.line([(x, y), (x + R.choice([3, 4, 6]), y)], fill=R.choice([(240, 210, 160, 34), (40, 22, 18, 40)]))
    grain(im, 6, 2.0).save(MAPS / "rug.jpg", quality=92)
    # --- main sign
    w, h = 1600, 420; n = multinoise(w, h, 53, [(180, 5), (44, 3), (2, 1.4)])
    im = Image.fromarray(np.uint8((np.array([24, 62, 62]) + n[..., None]).clip(0, 255))); d = ImageDraw.Draw(im, "RGBA")
    for inset, c, wd in [(14, "#d9b477", 6), (30, "#927951", 2), (46, "#d9b477", 2)]:
        d.rounded_rectangle((inset, inset, w - inset, h - inset), radius=30, outline=c, width=wd)
    for x in (105, w - 105):  # scissors motif
        d.ellipse((x - 30, h // 2 + 42, x - 2, h // 2 + 74), outline="#d9b477", width=6)
        d.ellipse((x + 2, h // 2 + 42, x + 30, h // 2 + 74), outline="#d9b477", width=6)
        d.line([(x - 16, h // 2 + 46), (x + 24, h // 2 - 78)], fill="#e8d9ae", width=7)
        d.line([(x + 16, h // 2 + 46), (x - 24, h // 2 - 78)], fill="#e8d9ae", width=7)
    atext(d, (w / 2, h * .40), "حلاق الحومة", font(168, ar=True), "#f5d99a")
    d.text((w / 2, h * .80), "S A L O N   D E   C O I F F U R E", font=font(40), fill="#d7bf91", anchor="mm")
    grain(im, 7, 1.6).save(MAPS / "sign.jpg", quality=95)
    # --- price poster (Darija, chalkboard)
    w, h = 640, 860; im = Image.new("RGB", (w, h), "#22332e"); d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle((14, 14, w - 14, h - 14), 26, outline="#b8a878", width=4)
    atext(d, (w / 2, 92), "الثمن", font(96, ar=True), "#f0d9a0")
    d.line([(80, 168), (w - 80, 168)], fill="#b8a878", width=3)
    rows = [("الحلاقة", "20"), ("اللحية", "10"), ("حلاقة ولحية", "25"), ("الدراري الصغار", "15")]
    for i, (label, price) in enumerate(rows):
        y = 258 + i * 138
        atext(d, (w - 56, y), label, font(56, ar=True), "#e9e2c8", anchor="rm")
        d.text((64, y), price, font=font(66), fill="#e8b96a", anchor="lm")
        if i < 3: d.line([(70, y + 66), (w - 70, y + 66)], fill=(184, 168, 120, 110), width=2)
    atext(d, (w / 2, h - 58), "مرحبا بيك", font(54, ar=True), "#d4a575")
    for _ in range(7000):
        x, y = R.randrange(w), R.randrange(h)
        d.line([(x, y), (x + R.randrange(1, 4), y - 1)], fill=(220, 212, 185, R.randrange(8, 34)))
    grain(im, 8, 1.4).save(MAPS / "poster_price.jpg", quality=93)
    # --- hairstyle poster: grid of head silhouettes with different cuts
    w, h = 760, 980; im = Image.new("RGB", (w, h), "#e9dcbc"); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle((10, 10, w - 10, h - 10), outline="#7a4a2e", width=6)
    atext(d, (w / 2, 74), "شنو بغيتي؟", font(76, ar=True), "#5d3320")
    skins = ["#c98d5f", "#a96f45", "#dbab7c", "#8f5a38", "#c98d5f", "#b57e52"]
    hairs = ["#241a14", "#17110d", "#3a2a1c", "#100c0a", "#2c2016", "#241a14"]
    for i in range(6):
        cx = 140 + (i % 3) * 240; cy = 300 + (i // 3) * 360
        d.rounded_rectangle((cx - 102, cy - 148, cx + 102, cy + 158), 18, outline="#a3805c", width=3)
        d.ellipse((cx - 62, cy - 92, cx + 62, cy + 66), fill=skins[i])           # face
        d.ellipse((cx - 70, cy - 18, cx - 50, cy + 22), fill=skins[i]); d.ellipse((cx + 50, cy - 18, cx + 70, cy + 22), fill=skins[i])
        d.rectangle((cx - 24, cy + 58, cx + 24, cy + 108), fill=skins[i])        # neck
        d.polygon([(cx - 84, cy + 158), (cx - 52, cy + 96), (cx + 52, cy + 96), (cx + 84, cy + 158)],
                  fill=R.choice(["#2c6e6a", "#a34d2c", "#31456b", "#7e3226", "#c8a15e", "#3d5a44"]))
        hc = hairs[i]
        if i == 0: d.pieslice((cx - 66, cy - 122, cx + 66, cy + 6), 180, 360, fill=hc)                    # classic
        elif i == 1:                                                                                     # fade + top
            d.pieslice((cx - 64, cy - 116, cx + 64, cy - 2), 180, 360, fill=hc)
            d.rounded_rectangle((cx - 40, cy - 138, cx + 44, cy - 78), 20, fill=hc)
        elif i == 2:                                                                                     # curly
            for _ in range(46):
                a = R.uniform(math.pi, 2 * math.pi); rr = R.uniform(30, 60)
                ex, ey = cx + rr * math.cos(a) * 1.05, cy - 40 + rr * math.sin(a) * .8
                d.ellipse((ex - 15, ey - 15, ex + 15, ey + 15), fill=hc)
        elif i == 3: d.pieslice((cx - 66, cy - 108, cx + 66, cy + 26), 180, 360, fill=hc)                # buzz
        elif i == 4:                                                                                     # slick back
            d.polygon([(cx - 64, cy - 30), (cx - 58, cy - 96), (cx + 20, cy - 126), (cx + 66, cy - 84), (cx + 62, cy - 26), (cx + 10, cy - 58), (cx - 40, cy - 52)], fill=hc)
        else:                                                                                            # mohawk-ish tuft
            d.pieslice((cx - 64, cy - 104, cx + 64, cy + 14), 180, 360, fill=hc)
            d.polygon([(cx - 16, cy - 84), (cx + 2, cy - 152), (cx + 22, cy - 84)], fill=hc)
        if i in (0, 4): d.arc((cx - 58, cy - 6, cx + 58, cy + 84), 15, 165, fill=hc, width=17)            # beard
        for ex in (-24, 24):
            d.ellipse((cx + ex - 6, cy - 14, cx + ex + 6, cy - 2), fill="#241a14")
            d.line([(cx + ex - 13, cy - 26), (cx + ex + 13, cy - 28)], fill=hc, width=6)
        d.arc((cx - 20, cy + 18, cx + 20, cy + 48), 15, 165, fill="#7a4630", width=5)
        d.text((cx, cy + 196 - 52), str(i + 1), font=font(40), fill="#7a4a2e", anchor="mm")
    grain(im, 10, 1.6).save(MAPS / "poster_hair.jpg", quality=93)
    # --- street seen through shop window (warm late afternoon)
    w, h = 1200, 1000; im = Image.new("RGB", (w, h)); d = ImageDraw.Draw(im, "RGBA")
    for y in range(h):
        t = y / h; c = tuple(int(a * (1 - t) + b * t) for a, b in zip((150, 190, 205), (244, 214, 160)))
        d.line([(0, y), (w, y)], fill=c)
    d.ellipse((880, 60, 1060, 240), fill=(255, 236, 190, 235))
    for layer, (base, cols) in enumerate([(430, [(196, 164, 128), (210, 178, 140)]),
                                           (540, [(178, 140, 104), (192, 156, 116), (160, 128, 100)])]):
        x = -40
        while x < w:
            ww = R.randrange(150, 290); top = base - R.randrange(0, 190)
            c = R.choice(cols); d.rectangle((x, top, x + ww, h), fill=c)
            d.rectangle((x + ww * .8, top, x + ww, h), fill=tuple(int(v * .88) for v in c))
            d.rectangle((x - 4, top - 8, x + ww + 4, top + 2), fill=tuple(int(v * 1.06) for v in c))
            for j in range(2):
                for k in range(3):
                    xx, yy = x + 26 + j * ww * .42, top + 44 + k * 118
                    if yy + 62 < h - 130:
                        d.rectangle((xx, yy, xx + 42, yy + 62), fill=(74, 96, 104))
                        d.line([(xx + 21, yy), (xx + 21, yy + 62)], fill="#cbb391", width=4)
            if R.random() < .7:  # rooftop dish / antenna
                xx = x + ww * .6; d.line([(xx, top), (xx + 6, top - 54)], fill="#6a5a48", width=4)
                d.pieslice((xx - 34, top - 78, xx + 34, top - 30), 200, 340, fill="#8a7a64")
            x += ww + R.randrange(2, 26)
    for i in range(9):  # awnings opposite
        x = -30 + i * 145
        d.polygon([(x, 800), (x + 138, 800), (x + 156, 884), (x + 14, 884)],
                  fill=R.choice(["#2c6e6a", "#a34d2c", "#c8a15e", "#7e4a3a"]))
        for s in range(5):
            d.line([(x + 12 + s * 30, 802), (x + 24 + s * 30, 882)], fill=(255, 244, 214, 70), width=7)
    d.rectangle((0, 884, w, h), fill=(146, 118, 92))
    im = im.filter(ImageFilter.GaussianBlur(2.2))
    grain(im, 12, 1.2).save(MAPS / "street.jpg", quality=92)
    # --- small calendar / football-ish poster (original, no logos)
    w, h = 520, 680; im = Image.new("RGB", (w, h), "#f2ead2"); d = ImageDraw.Draw(im, "RGBA")
    d.rectangle((0, 0, w, 120), fill="#a33327")
    atext(d, (w / 2, 62), "المنتخب", font(72, ar=True), "#f7ecd2")
    d.ellipse((w / 2 - 130, 190, w / 2 + 130, 450), fill="#fbf7ea", outline="#3a3a3a", width=5)
    for a in range(0, 360, 72):
        px, py = w / 2 + 78 * math.cos(math.radians(a)), 320 + 78 * math.sin(math.radians(a))
        d.polygon([(px + 34 * math.cos(math.radians(a + k * 72)), py + 34 * math.sin(math.radians(a + k * 72))) for k in range(5)], fill="#2e2e2e")
    d.polygon([(w / 2 + 40 * math.cos(math.radians(k * 72 - 90)), 320 + 40 * math.sin(math.radians(k * 72 - 90))) for k in range(5)], fill="#2e2e2e")
    d.rectangle((0, 520, w, h), fill="#1f5c3d")
    atext(d, (w / 2, 600), "ديما مغرب", font(76, ar=True), "#f7ecd2")
    grain(im, 13, 1.5).save(MAPS / "poster_ball.jpg", quality=92)
    print("textures ->", MAPS)

if __name__ == "__main__" and "--textures" in sys.argv:
    make_textures(); sys.exit(0)

# ---------------------------------------------------------------- Blender build
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = min(24, int(next((a[10:] for a in ARGS if a.startswith("--samples=")), "24")))
PCT = int(next((a[6:] for a in ARGS if a.startswith("--pct=")), "100"))
OUT = Path(next((a[6:] for a in ARGS if a.startswith("--out=")), str(HERE)))
PLATES = [a for a in ARGS if not a.startswith("--")] or ["wide", "medium", "close", "portrait", "portrait_close"]
if not (MAPS / "sign.jpg").is_file():
    subprocess.run([sys.executable if "python" in Path(sys.executable).name else "python3",
                    str(HERE / "build_barbershop.py"), "--textures"], check=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.samples = SAMPLES; cy.use_denoising = False  # locked: no OIDN (Dot recipe)
try: cy.denoiser = "OPENIMAGEDENOISE"  # unused: denoising off
except Exception: pass
cy.max_bounces = 5; cy.diffuse_bounces = 4; cy.glossy_bounces = 4; cy.transmission_bounces = 2
cy.sample_clamp_indirect = 3.0; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
scene.render.image_settings.file_format = "PNG"; scene.render.image_settings.color_mode = "RGB"
scene.render.resolution_percentage = PCT
scene.view_settings.view_transform = "AgX"
try: scene.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
scene.view_settings.exposure = -0.05
world = bpy.data.worlds.new("warm room bounce"); scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.16, 0.10, 0.06, 1); bg.inputs[1].default_value = 0.55

R = random.Random(7)
def srgb(hexs):
    h = hexs.lstrip("#"); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v) + (1,)
def mat(name, col, rough=0.65, metal=0.0, noise=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = srgb(col) if isinstance(col, str) else col
    bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metal
    if emit:
        bs.inputs["Emission Color"].default_value = srgb(col) if isinstance(col, str) else col
        bs.inputs["Emission Strength"].default_value = emit
    if noise:
        nt = m.node_tree
        tex = nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = noise
        tex.inputs["Detail"].default_value = 4.0
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.012
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.82, 0.82, 0.82, 1); ramp.color_ramp.elements[1].color = (1.08, 1.08, 1.08, 1)
        mix = nt.nodes.new("ShaderNodeMixRGB"); mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
        mix.inputs[1].default_value = bs.inputs["Base Color"].default_value
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
        nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], mix.inputs[2])
        nt.links.new(mix.outputs["Color"], bs.inputs["Base Color"])
    return m
def imat(name, file, rough=0.7, emit=0.0, bump=0.25):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = rough
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(str(MAPS / file))
    nt.links.new(tex.outputs["Color"], bs.inputs["Base Color"])
    if bump:
        b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump; b.inputs["Distance"].default_value = 0.008
        nt.links.new(tex.outputs["Color"], b.inputs["Height"]); nt.links.new(b.outputs["Normal"], bs.inputs["Normal"])
    if emit:
        bs.inputs["Emission Strength"].default_value = emit
        nt.links.new(tex.outputs["Color"], bs.inputs["Emission Color"])
    return m

CREAM = imat("limewashed cream plaster", "plaster_cream.jpg", .88, bump=.35)
TEALW = imat("deep teal plaster", "plaster_teal.jpg", .86, bump=.35)
SAGE = imat("sage plaster", "plaster_sage.jpg", .88, bump=.3)
ZELL = imat("cobalt zellige wainscot", "zellige.jpg", .28, bump=.5)
FLOOR = imat("cement tile floor", "floor_tiles.jpg", .42, bump=.3)
WOOD = imat("cedar wood", "wood.jpg", .58, bump=.3)
WOODD = mat("dark stained wood", "#4a3220", .55, noise=18)
MARBLE = imat("marble counter", "marble.jpg", .22, bump=.08)
RUG = imat("woven runner rug", "rug.jpg", .95, bump=.4)
BRASS = mat("aged brass", "#b08a4a", .34, 1.0, noise=30)
CHROME = mat("polished chrome", "#d8dde0", .12, 1.0)
IRON = mat("blackened iron", "#2b2b2e", .5, .8, noise=24)
MIRROR = mat("mirror glass", "#aebfb9", .055, 1.0)
GLASS = mat("window glass", "#cfe4e2", .06, 0.0)
GLASS.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.18
try: GLASS.surface_render_method = "DITHERED"
except Exception: pass
LEATH = {c: mat("leather " + c, h, .48, noise=55) for c, h in
         [("oxblood", "#6e2a24"), ("teal", "#1f5c58"), ("tan", "#9a6a3e"), ("black", "#2e2a28")]}
TEALP = mat("painted teal cabinetry", "#1e5a56", .5, noise=22)
CREAMP = mat("painted cream trim", "#e6d3ac", .6, noise=20)
TERRA = mat("terracotta", "#a85a38", .8, noise=28)
WHITE = mat("ceramic white", "#f2ecdc", .3, noise=40)
TOWEL = mat("cotton towel", "#e8e2d2", .95, noise=70)
TOWELB = mat("striped towel blue", "#7fa3b8", .95, noise=70)
GREEN = mat("plant green", "#3d6b34", .8, noise=30)
BULB = mat("warm bulb", "#ffd9a0", .4, emit=6.0)
SHADE = mat("enamel pendant shade", "#1e5a56", .35, .3, noise=16)
RED = mat("barber red", "#a33327", .45, noise=20)

def link(ob, m=None):
    if m: ob.data.materials.append(m)
    return ob
def box(n, loc, size, m, bev=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object; o.name = n
    o.dimensions = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bev:
        mod = o.modifiers.new("soft edge", "BEVEL"); mod.width = bev; mod.segments = 3
    return link(o, m)
def cyl(n, loc, r, depth, m, rot=(0, 0, 0), verts=28):
    bpy.ops.mesh.primitive_cylinder_add(location=loc, rotation=rot, radius=r, depth=depth, vertices=verts)
    o = bpy.context.object; o.name = n; return link(o, m)
def ball(n, loc, r, m, sc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(location=loc, radius=r, segments=24, ring_count=16)
    o = bpy.context.object; o.name = n; o.scale = sc; bpy.ops.object.shade_smooth(); return link(o, m)
def rod(n, a, b, r, m):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(location=(a + b) / 2, radius=r, depth=d.length, vertices=14)
    o = bpy.context.object; o.name = n
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return link(o, m)
def lathe(n, x, y, z, profile, m, seg=26, rotz=0.0):
    verts, faces = [], []
    for r_, h in profile:
        for i in range(seg):
            a = 2 * math.pi * i / seg + rotz; verts.append((x + r_ * math.cos(a), y + r_ * math.sin(a), z + h))
    for j in range(len(profile) - 1):
        for i in range(seg):
            faces.append((j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i))
    me = bpy.data.meshes.new(n); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    return link(o, m)
def plane(n, loc, size, m, rot=(0, 0, 0), uvrep=(1, 1)):
    bpy.ops.mesh.primitive_plane_add(location=loc, rotation=rot); o = bpy.context.object; o.name = n
    o.dimensions = (size[0], size[1], 0); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if uvrep != (1, 1):
        uv = o.data.uv_layers.active
        for loop in uv.data: loop.uv = (loop.uv[0] * uvrep[0], loop.uv[1] * uvrep[1])
    return link(o, m)
def wall_uv(o, w, h, rep):
    uv = o.data.uv_layers.active
    for loop in uv.data: loop.uv = (loop.uv[0] * w / rep, loop.uv[1] * h / rep)
def arch_face(n, cx, y, zb, w, h, m, arch_h=None):
    """Flat arched panel (rectangle + semicircular top) facing -Y, UV 0..1."""
    arch_h = arch_h if arch_h is not None else w / 2
    pts = [(cx - w / 2, zb), (cx + w / 2, zb), (cx + w / 2, zb + h - arch_h)]
    for i in range(1, 17):
        a = math.pi * i / 16
        pts.append((cx + (w / 2) * math.cos(a), zb + h - arch_h + arch_h * math.sin(a)))
    pts.append((cx - w / 2, zb + h - arch_h))
    verts = [(x, y, z) for x, z in pts] + [(cx, y, zb + h * 0.45)]
    c = len(verts) - 1; faces = [(c, i, (i + 1) % (len(pts))) for i in range(len(pts))]
    me = bpy.data.meshes.new(n); me.from_pydata(verts, [], faces); me.update()
    uv = me.uv_layers.new()
    for loop in me.loops:
        vx, _, vz = verts[loop.vertex_index]
        uv.data[loop.index].uv = ((vx - (cx - w / 2)) / w, (vz - zb) / h)
    o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o)
    return link(o, m)
def arch_frame(n, cx, y, zb, w, h, m, tube=0.035, arch_h=None):
    arch_h = arch_h if arch_h is not None else w / 2
    pts = [(cx - w / 2, y, zb), (cx - w / 2, y, zb + h - arch_h)]
    for i in range(1, 20):
        a = math.pi - math.pi * i / 20
        pts.append((cx + (w / 2) * math.cos(a), y, zb + h - arch_h + arch_h * math.sin(a)))
    pts += [(cx + w / 2, y, zb + h - arch_h), (cx + w / 2, y, zb)]
    cu = bpy.data.curves.new(n, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = tube; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts): p.co = (*co, 1)
    o = bpy.data.objects.new(n, cu); bpy.context.collection.objects.link(o); return link(o, m)

# ---------------------------------------------------------------- architecture
# Room: x[-4.6,4.6] back wall y=3.2, floor to y=-3.6, ceiling z=3.5. Camera looks +Y.
BW, LW, RW, CEIL = 3.2, -4.6, 4.6, 3.5
floor = plane("cement tile floor", (0, -0.2, 0), (9.2, 7.6), FLOOR, uvrep=(9, 7.5))
# back wall: cream upper + zellige wainscot + teal frieze band
plane("back wall cream", (0, BW, 2.28), (9.2, 2.44), CREAM, rot=(math.pi / 2, 0, 0), uvrep=(3.2, 1))
plane("back wall zellige wainscot", (0, BW - 0.015, 0.53), (9.2, 1.06), ZELL, rot=(math.pi / 2, 0, 0), uvrep=(14, 1.65))
box("wainscot cap rail", (0, BW - 0.045, 1.08), (9.2, 0.07, 0.045), WOODD, bev=0.01)
plane("back wall teal frieze", (0, BW - 0.01, 3.28), (9.2, 0.44), TEALW, rot=(math.pi / 2, 0, 0), uvrep=(3.2, .3))
box("frieze brass line", (0, BW - 0.03, 3.05), (9.2, 0.03, 0.03), BRASS)
box("back skirting", (0, BW - 0.03, 0.05), (9.2, 0.05, 0.1), WOODD)
# side walls (teal left w/ window, sage-cream right w/ bench+posters), zellige wainscot both
for sx, wm, nm in [(LW, TEALW, "left"), (RW, CREAM, "right")]:
    sgn = 1 if sx < 0 else -1
    if nm == "left":  # segments around the shop-window opening y[-0.9,2.0] z[0.72,3.14]
        plane("left wall front segment", (sx, -2.25, 2.28), (2.7, 2.44), wm, rot=(math.pi / 2, 0, math.pi / 2), uvrep=(1, 1))
        plane("left wall back segment", (sx, 2.6, 2.28), (1.2, 2.44), wm, rot=(math.pi / 2, 0, math.pi / 2), uvrep=(.5, 1))
        plane("left wall above window", (sx, 0.55, 3.32), (2.9, 0.36), wm, rot=(math.pi / 2, 0, math.pi / 2), uvrep=(1, .2))
        plane("left wall below window", (sx, 0.55, 0.36), (2.9, 0.72), wm, rot=(math.pi / 2, 0, math.pi / 2), uvrep=(1, .3))
    else:
        plane(nm + " wall", (sx, -0.2, 2.28), (7.6, 2.44), wm, rot=(math.pi / 2, 0, math.pi / 2 * sgn), uvrep=(2.6, 1))
    plane(nm + " zellige wainscot", (sx - sgn * 0.015, -0.2, 0.53), (7.6, 1.06), ZELL,
          rot=(math.pi / 2, 0, math.pi / 2 * sgn), uvrep=(11, 1.65))
    box(nm + " wainscot cap", (sx - sgn * 0.045, -0.2, 1.08), (0.07, 7.6, 0.045), WOODD, bev=0.01)
    box(nm + " skirting", (sx - sgn * 0.03, -0.2, 0.05), (0.05, 7.6, 0.1), WOODD)
# ceiling + cedar beams + coffers
plane("ceiling", (0, -0.2, CEIL), (9.2, 7.6), mat("warm ceiling plaster", "#cbb391", .9, noise=14), rot=(math.pi, 0, 0))
for i, by in enumerate([-2.6, -0.9, 0.8, 2.5]):
    box(f"cedar ceiling beam {i}", (0, by, CEIL - 0.09), (9.2, 0.18, 0.18), WOOD, bev=0.015)
for bx in (-3.0, 0.0, 3.0):
    box("ceiling cross batten", (bx, -0.2, CEIL - 0.03), (0.09, 7.6, 0.06), WOODD)
# corner pilasters with capitals (back wall)
for px in (-4.25, -1.28, 1.02, 3.32):
    box("pilaster", (px, BW - 0.07, 2.05), (0.24, 0.12, 2.0), TEALP, bev=0.015)
    box("pilaster capital", (px, BW - 0.08, 3.02), (0.34, 0.16, 0.09), CREAMP, bev=0.01)
    box("pilaster base", (px, BW - 0.08, 1.13), (0.32, 0.15, 0.1), CREAMP, bev=0.01)
# rug runner down the queue aisle
plane("queue runner rug", (-0.15, -0.80, 0.012), (1.75, 3.25), RUG)
box("rug fringe shadow edge", (-0.15, -2.45, 0.006), (1.75, 0.05, 0.012), mat("rug edge", "#5d2620", .95))

# ---------------------------------------------------------------- shop window (left wall) + street
WY, WW, WZB, WH = 0.55, 2.9, 0.72, 2.42   # centre y, width along y, sill z, height
street = imat("sunlit street opposite", "street.jpg", .9, emit=1.15, bump=0)
plane("street view outside window", (LW - 0.55, WY, WZB + WH / 2), (WW + 1.2, WH + 0.9), street, rot=(math.pi / 2, 0, math.pi / 2))
# recess reveal + frame + mullions + arch transom
box("window sill", (LW + 0.09, WY, WZB - 0.03), (0.24, WW + 0.24, 0.07), MARBLE, bev=0.015)
for dy in (-WW / 2, WW / 2):
    box("window jamb", (LW + 0.05, WY + dy, WZB + WH / 2), (0.12, 0.11, WH), TEALP, bev=0.01)
box("window head", (LW + 0.05, WY, WZB + WH), (0.12, WW + 0.11, 0.11), TEALP, bev=0.01)
for i in range(1, 4):
    box("window mullion V", (LW + 0.03, WY - WW / 2 + i * WW / 4, WZB + WH / 2), (0.055, 0.05, WH), TEALP)
for fz in (0.34, 0.62, 0.85):
    box("window mullion H", (LW + 0.03, WY, WZB + WH * fz), (0.055, WW, 0.05), TEALP)
plane("window glass", (LW - 0.02, WY, WZB + WH / 2), (WW, WH), GLASS, rot=(math.pi / 2, 0, math.pi / 2))
# painted gold lettering strip on glass (sign texture reused small = shop name on window)
plane("gold name on window glass", (LW + 0.015, WY, 2.62), (2.2, 0.42),
      imat("window lettering", "sign.jpg", .4, emit=0.12, bump=0), rot=(math.pi / 2, 0, math.pi / 2))
# plants on sill
def plant(x, y, z, s=1.0):
    lathe("terracotta pot", x, y, z, [(0.001, 0), (0.085 * s, 0), (0.105 * s, 0.16 * s), (0.12 * s, 0.19 * s), (0.115 * s, 0.23 * s)], TERRA)
    for i in range(11):
        a = R.uniform(0, 6.28); lean = R.uniform(0.05, 0.30) * s; hh = R.uniform(0.3, 0.62) * s
        rod("plant stem", (x, y, z + 0.2 * s), (x + lean * math.cos(a), y + lean * math.sin(a), z + 0.2 * s + hh), 0.008 * s, GREEN)
        ball("leaf", (x + lean * math.cos(a), y + lean * math.sin(a), z + 0.2 * s + hh), 0.055 * s, GREEN, sc=(1.5, 0.55, 0.8))
plant(LW + 0.16, WY - 1.05, WZB + 0.01, 0.9); plant(LW + 0.16, WY + 1.12, WZB + 0.01, 0.75)
# barber pole (FG left, by window): striped drum, brass caps, wall bracket
pole_x, pole_y = LW + 0.42, -1.55
rod("pole bracket", (LW + 0.02, pole_y, 2.62), (pole_x, pole_y, 2.62), 0.022, IRON)
cyl("pole top cap", (pole_x, pole_y, 2.56), 0.115, 0.09, BRASS)
ball("pole finial", (pole_x, pole_y, 2.66), 0.055, BRASS)
# helical stripes: small boxes spiralling around drum
cyl("pole glass drum", (pole_x, pole_y, 2.08), 0.105, 0.88, WHITE)
for i in range(64):
    t = i / 64; a = t * math.pi * 5.2
    for off, mm in [(0, RED), (math.pi, mat("pole blue", "#274b73", .4))]:
        aa = a + off
        box("pole stripe", (pole_x + 0.104 * math.cos(aa), pole_y + 0.104 * math.sin(aa), 1.68 + t * 0.8),
            (0.028, 0.075, 0.062), mm, rot=(0, 0, aa))
cyl("pole bottom cap", (pole_x, pole_y, 1.60), 0.115, 0.09, BRASS)
rod("pole lower bracket", (LW + 0.02, pole_y, 1.52), (pole_x, pole_y, 1.52), 0.02, IRON)

# ---------------------------------------------------------------- mirror stations + vanity
STATIONS = [-2.75, -0.45, 1.85]
# long vanity counter
box("vanity carcass", (-0.45, 2.94, 0.42), (6.9, 0.5, 0.84), TEALP, bev=0.02)
box("marble counter top", (-0.45, 2.92, 0.875), (7.05, 0.58, 0.055), MARBLE, bev=0.012)
box("vanity plinth", (-0.45, 2.96, 0.045), (6.9, 0.46, 0.09), WOODD)
for i in range(9):
    dx = -3.55 + i * 0.775
    box("drawer front", (dx, 2.685, 0.66), (0.66, 0.03, 0.24), mat("drawer teal", "#25655f", .5, noise=20), bev=0.012)
    box("cupboard front", (dx, 2.685, 0.30), (0.66, 0.03, 0.42), mat("cupboard teal", "#1b4f4b", .52, noise=20), bev=0.012)
    ball("brass knob", (dx, 2.655, 0.66), 0.021, BRASS)
    rod("cupboard handle", (dx - 0.09, 2.655, 0.47), (dx + 0.09, 2.655, 0.47), 0.011, BRASS)
for sx in STATIONS:
    arch_face("arched mirror glass", sx, BW - 0.045, 1.12, 1.06, 1.78, MIRROR)
    arch_frame("mirror brass arch frame", sx, BW - 0.055, 1.12, 1.12, 1.84, BRASS, tube=0.032)
    box("mirror sill shelf", (sx, BW - 0.16, 1.10), (1.24, 0.26, 0.04), WOOD, bev=0.01)
    # small wall sconces flanking each mirror
    for dx in (-0.72, 0.72):
        rod("sconce arm", (sx + dx, BW - 0.02, 2.28), (sx + dx, BW - 0.17, 2.34), 0.014, BRASS)
        lathe("sconce shade", sx + dx, BW - 0.18, 2.30, [(0.012, 0.10), (0.075, 0.015), (0.085, 0.0)], SHADE)
        ball("sconce bulb", (sx + dx, BW - 0.18, 2.30), 0.032, BULB)
# bulb string around centre mirror (classic barbershop)
for i in range(15):
    t = i / 14; a = math.pi * (1 - t)
    bx = STATIONS[1] + 0.66 * math.cos(a); bz = 2.36 + 0.62 * math.sin(a)
    ball("mirror bulb", (bx, BW - 0.10, bz), 0.027, BULB)
for bz in (1.30, 1.62, 1.94):
    for dx in (-0.66, 0.66): ball("mirror bulb", (STATIONS[1] + dx, BW - 0.10, bz), 0.027, BULB)
# main sign above mirrors
box("sign board", (-0.45, BW - 0.15, 3.0), (3.1, 0.07, 0.62), WOODD, bev=0.02)
plane("حلاق الحومة sign", (-0.45, BW - 0.19, 3.0), (3.0, 0.54), imat("shop sign", "sign.jpg", .45, emit=0.06, bump=.1),
      rot=(math.pi / 2, 0, 0))
# towel rail + towels under centre mirror
rod("towel rail", (-1.15, 2.60, 0.78), (0.25, 2.60, 0.78), 0.014, CHROME)
for i, tx in enumerate([-0.95, -0.45, 0.05]):
    box("hanging towel", (tx, 2.60, 0.56), (0.34, 0.035, 0.46), TOWEL if i != 1 else TOWELB, bev=0.03)

# ---------------------------------------------------------------- barber chairs
def barber_chair(x, y, rotz, leather, name):
    """Chair facing +Y (toward mirror), rotated rotz about its centre. Returns seat centre."""
    g = []
    def L(dx, dy):  # local -> world
        c, s = math.cos(rotz), math.sin(rotz)
        return (x + dx * c - dy * s, y + dx * s + dy * c)
    cyl(name + " round base", (x, y, 0.035), 0.34, 0.07, CHROME)
    cyl(name + " base dome", (x, y, 0.10), 0.20, 0.07, CHROME)
    cyl(name + " hydraulic column", (x, y, 0.30), 0.055, 0.34, CHROME)
    box(name + " seat mechanism", (x, y, 0.50), (0.44, 0.42, 0.09), IRON, bev=0.02, rot=(0, 0, rotz))
    sx, sy = L(0, 0.02)
    box(name + " seat cushion", (sx, sy, 0.60), (0.62, 0.58, 0.15), leather, bev=0.055, rot=(0, 0, rotz))
    # button tufts on seat
    for dx in (-0.18, 0, 0.18):
        for dy in (-0.14, 0.06):
            bx, by = L(dx, dy); ball(name + " tuft", (bx, by, 0.678), 0.016, leather, sc=(1, 1, 0.45))
    bx, by = L(0, -0.34)  # backrest (behind sitter, toward camera)
    box(name + " backrest", (bx, by, 1.02), (0.60, 0.14, 0.72), leather, bev=0.06, rot=(-0.10, 0, rotz))
    for dx in (-0.17, 0, 0.17):
        for dz in (0.88, 1.08, 1.26):
            tx, ty = L(dx, -0.425); ball(name + " back tuft", (tx, ty, dz), 0.017, leather, sc=(1, 0.5, 1))
    hx, hy = L(0, -0.40)
    rod(name + " headrest posts", (*L(-0.10, -0.38), 1.36), (*L(-0.10, -0.40), 1.52), 0.014, CHROME)
    rod(name + " headrest posts", (*L(0.10, -0.38), 1.36), (*L(0.10, -0.40), 1.52), 0.014, CHROME)
    box(name + " headrest", (hx, hy, 1.58), (0.34, 0.09, 0.16), leather, bev=0.04, rot=(-0.10, 0, rotz))
    for side in (-1, 1):  # armrests
        ax, ay = L(side * 0.37, -0.02)
        rod(name + " arm support", (*L(side * 0.33, -0.26), 0.62), (*L(side * 0.37, -0.24), 0.86), 0.02, CHROME)
        rod(name + " arm support", (*L(side * 0.33, 0.20), 0.58), (*L(side * 0.37, 0.16), 0.86), 0.02, CHROME)
        box(name + " arm pad", (ax, ay, 0.90), (0.11, 0.52, 0.07), leather, bev=0.03, rot=(0, 0, rotz))
    # footrest: chrome frame + tread plate toward mirror
    for side in (-1, 1):
        rod(name + " footrest leg", (*L(side * 0.24, 0.18), 0.46), (*L(side * 0.26, 0.52), 0.16), 0.018, CHROME)
    fx, fy = L(0, 0.56)
    box(name + " foot plate", (fx, fy, 0.14), (0.52, 0.30, 0.035), CHROME, bev=0.01, rot=(0.5, 0, rotz))
    for i in range(4):
        rx, ry = L(0, 0.47 + i * 0.065)
        box(name + " foot tread", (rx, ry, 0.175 - i * 0.028), (0.46, 0.028, 0.012), IRON, rot=(0.5, 0, rotz))
    rod(name + " recline lever", (*L(0.30, -0.05), 0.52), (*L(0.48, -0.16), 0.44), 0.013, CHROME)
    lx, ly = L(0.50, -0.18); ball(name + " lever knob", (lx, ly, 0.43), 0.028, WOODD)
    return (x, y, 0.68)
SEATS = [barber_chair(-2.75, 1.92, -0.16, LEATH["oxblood"], "chair L"),
         barber_chair(-0.45, 1.86, 0.10, LEATH["teal"], "chair C"),
         barber_chair(1.85, 1.94, 0.42, LEATH["tan"], "chair R")]
# cape draped on centre chair back + neck strip
box("barber cape on chair", (-0.55, 1.46, 0.94), (0.44, 0.045, 0.72), mat("cape cloth", "#2a3a58", .92, noise=60), bev=0.05, rot=(0.14, 0, 0.16))
box("cape stripe", (-0.52, 1.44, 1.24), (0.52, 0.055, 0.07), WHITE, bev=0.02, rot=(0.06, 0, 0.10))
# hair clippings piles near chairs
for cx, cy_ in [(-2.4, 1.45), (-0.1, 1.35), (2.25, 1.5), (0.7, 0.9)]:
    cyl("hair clippings", (cx, cy_, 0.014), R.uniform(0.07, 0.12), 0.007, mat("clippings", "#3a2a1c", 1.0, noise=90), verts=14)

# ---------------------------------------------------------------- bottles, jars, tools
BOTTLE_COLS = ["#7a4a1e", "#1e5c58", "#31456b", "#8a2f24", "#c8a15e", "#3d5a44", "#5d3a6e", "#b8c4c0"]
def bottle(x, y, z, s=1.0, col=None, label=True):
    m = mat("bottle glass", col or R.choice(BOTTLE_COLS), .18, noise=8)
    lathe("tonic bottle", x, y, z, [(0.001, 0), (0.042 * s, 0), (0.046 * s, 0.02 * s), (0.046 * s, 0.13 * s),
                                    (0.020 * s, 0.175 * s), (0.018 * s, 0.21 * s)], m)
    cyl("bottle cap", (x, y, z + 0.225 * s), 0.021 * s, 0.035 * s, R.choice([BRASS, IRON, RED]))
    if label: cyl("bottle label", (x, y, z + 0.075 * s), 0.0475 * s, 0.07 * s, WHITE)
def jar(x, y, z, s=1.0, col=None):
    lathe("pomade jar", x, y, z, [(0.001, 0), (0.05 * s, 0), (0.055 * s, 0.03 * s), (0.055 * s, 0.085 * s)], 
          mat("jar glass", col or R.choice(BOTTLE_COLS), .22))
    cyl("jar lid", (x, y, z + 0.095 * s), 0.056 * s, 0.022 * s, R.choice([BRASS, WOODD, RED]))
def spray(x, y, z, s=1.0):
    lathe("spray bottle", x, y, z, [(0.001, 0), (0.04 * s, 0), (0.045 * s, 0.16 * s), (0.02 * s, 0.20 * s)],
          mat("spray plastic", "#d8e2e0", .35))
    box("spray trigger", (x + 0.03 * s, y, z + 0.225 * s), (0.11 * s, 0.03 * s, 0.035 * s), RED, bev=0.01)
def clippers(x, y, z, rotz=0.0):
    box("electric clippers", (x, y, z + 0.035), (0.055, 0.15, 0.07), IRON, bev=0.018, rot=(0, 0, rotz))
    box("clipper blade", (x - 0.075 * math.sin(rotz), y + 0.075 * math.cos(rotz), z + 0.045),
        (0.06, 0.035, 0.02), CHROME, rot=(0, 0, rotz))
    ball("clipper dial", (x, y, z + 0.078), 0.016, RED, sc=(1, 1, 0.6))
def scissors(x, y, z, rotz=0.0):
    for sgn in (-1, 1):
        a = rotz + sgn * 0.16
        rod("scissor blade", (x, y, z + 0.012), (x + 0.13 * math.sin(a), y + 0.13 * math.cos(a), z + 0.012), 0.006, CHROME)
        bpy.ops.mesh.primitive_torus_add(location=(x - 0.045 * math.sin(a) + sgn * 0.02, y - 0.045 * math.cos(a), z + 0.012),
                                         major_radius=0.024, minor_radius=0.006)
        o = bpy.context.object; o.name = "scissor handle"; link(o, BRASS)
def comb(x, y, z, rotz=0.0, col="#241a14"):
    box("comb spine", (x, y, z + 0.012), (0.035, 0.17, 0.012), mat("comb", col, .5), rot=(0, 0, rotz))
    for i in range(9):
        t = -0.07 + i * 0.0175
        box("comb tooth", (x + 0.028 * math.cos(rotz) - t * math.sin(rotz), y - 0.028 * math.sin(rotz) + t * math.cos(rotz), z + 0.01),
            (0.03, 0.006, 0.008), mat("comb", col, .5), rot=(0, 0, rotz))
def mug_brushes(x, y, z):
    lathe("brush mug", x, y, z, [(0.001, 0), (0.045, 0), (0.052, 0.09), (0.055, 0.11)], WHITE)
    for i in range(4):
        a = R.uniform(0, 6.28); dx, dy = 0.025 * math.cos(a), 0.025 * math.sin(a)
        rod("brush handle", (x + dx, y + dy, z + 0.08), (x + dx * 2.2, y + dy * 2.2, z + 0.24), 0.011, WOODD)
        ball("brush bristles", (x + dx * 2.2, y + dy * 2.2, z + 0.26), 0.026, mat("bristle", "#d9c8a0", .95, noise=60), sc=(1, 1, 1.25))
# counter dressing per station
for sx in STATIONS:
    bottle(sx - 0.52, 2.98, 0.905, 1.0); bottle(sx - 0.38, 3.02, 0.905, 0.8)
    jar(sx + 0.44, 3.0, 0.905, 1.0); jar(sx + 0.58, 2.96, 0.905, 0.8)
    spray(sx + 0.30, 2.86, 0.905, 0.95)
    clippers(sx - 0.18, 2.82, 0.905, R.uniform(-0.5, 0.5))
    scissors(sx + 0.08, 2.80, 0.905, R.uniform(0, 3))
    comb(sx - 0.34, 2.80, 0.905, R.uniform(-0.6, 0.6), R.choice(["#241a14", "#a33327", "#274b73"]))
    mug_brushes(sx + 0.62, 2.84, 0.905)
    # folded towel stack + talc tin
    box("folded towels", (sx - 0.62, 2.84, 0.95), (0.30, 0.22, 0.09), TOWEL, bev=0.03)
    box("folded towel top", (sx - 0.62, 2.84, 1.025), (0.27, 0.20, 0.06), TOWELB, bev=0.025)
# shelves: right back corner (bottles) + between mirrors (jars/radio)
def shelf(x, y, z, w, along_x=True):
    if along_x:
        box("wood shelf", (x, y, z), (w, 0.24, 0.04), WOOD, bev=0.01)
        for dx in (-w / 2 + 0.12, w / 2 - 0.12):
            rod("shelf bracket", (x + dx, y + 0.10, z - 0.02), (x + dx, y - 0.06, z - 0.20), 0.014, IRON)
    else:
        box("wood shelf", (x, y, z), (0.24, w, 0.04), WOOD, bev=0.01)
for sz in (1.78, 2.24):
    shelf(3.85, 3.02, sz, 1.35)
    for i in range(6):
        bx = 3.30 + i * 0.21 + R.uniform(-0.02, 0.02)
        (bottle if i % 2 == 0 else jar)(bx, 3.02 + R.uniform(-0.03, 0.03), sz + 0.02, R.uniform(0.85, 1.25))
shelf(-1.60, 3.04, 2.30, 0.95)
for i in range(4): jar(-1.92 + i * 0.22, 3.04, 2.32, 1.05)
shelf(0.70, 3.04, 2.30, 0.95)
# radio on shelf
box("radio body", (0.62, 3.03, 2.45), (0.42, 0.16, 0.24), mat("radio bakelite", "#7a3a26", .4, noise=14), bev=0.03)
cyl("radio speaker", (0.50, 2.94, 2.45), 0.075, 0.02, mat("speaker cloth", "#c8a15e", .9, noise=50), rot=(math.pi / 2, 0, 0))
for dx in (0.74, 0.86): cyl("radio knob", (dx, 2.94, 2.42), 0.024, 0.03, BRASS, rot=(math.pi / 2, 0, 0))
rod("radio antenna", (0.80, 3.06, 2.56), (1.14, 2.96, 3.02), 0.006, CHROME)
bottle(1.02, 3.05, 2.32, 0.9)
# sink in right corner of counter run + faucet
lathe("ceramic basin", 3.05, 2.92, 0.78, [(0.05, 0), (0.24, 0.02), (0.30, 0.10), (0.31, 0.14)], WHITE)
rod("faucet riser", (3.05, 3.10, 0.90), (3.05, 3.10, 1.12), 0.018, CHROME)
rod("faucet spout", (3.05, 3.10, 1.12), (3.05, 2.94, 1.10), 0.015, CHROME)
for dx in (-0.11, 0.11): ball("tap handle", (3.05 + dx, 3.10, 1.06), 0.028, RED if dx < 0 else mat("tap blue", "#274b73", .4))
# broom + dustpan leaning by left station, bucket
rod("broom handle", (-3.95, 2.72, 0.06), (-4.18, 3.02, 1.42), 0.018, WOOD)
box("broom head", (-3.93, 2.70, 0.09), (0.30, 0.07, 0.16), mat("broom straw", "#c8a15e", 1.0, noise=70), bev=0.03, rot=(0, 0.12, 0.1))
lathe("galvanised bucket", -3.55, 2.45, 0, [(0.13, 0), (0.17, 0.30), (0.185, 0.33)], mat("galvanised", "#9aa4a6", .45, .85, noise=30))

# ---------------------------------------------------------------- waiting bench (right wall) = the queue
BX = 4.22
box("bench base", (BX, 0.05, 0.24), (0.62, 3.9, 0.42), WOOD, bev=0.02)
box("bench seat cushion", (BX - 0.03, 0.05, 0.50), (0.60, 3.85, 0.13), LEATH["oxblood"], bev=0.045)
for i in range(5):
    by = -1.55 + i * 0.80
    box("bench back cushion", (BX + 0.24, by, 0.92), (0.13, 0.68, 0.62), LEATH["oxblood"] if i % 2 == 0 else LEATH["tan"], bev=0.05)
    ball("bench tuft", (BX + 0.165, by, 0.92), 0.018, WOODD, sc=(0.5, 1, 1))
box("bench back rail", (BX + 0.30, 0.05, 1.30), (0.08, 3.9, 0.09), WOODD, bev=0.015)
for by in (-1.95, 2.05):
    box("bench end panel", (BX, by, 0.42), (0.66, 0.09, 0.84), WOOD, bev=0.02)
    ball("bench finial", (BX - 0.2, by, 0.90), 0.05, BRASS)
for i, by in enumerate([-1.35, -0.45, 0.5, 1.4]):  # throw cushions
    box("waiting cushion", (BX + 0.12, by, 0.68), (0.20, 0.42, 0.40),
        mat("cushion cloth", ["#b08d52", "#2c6058", "#8f452a", "#2e3f5c"][i], .92, noise=55), bev=0.07, rot=(0, 0.06, R.uniform(-0.08, 0.08)))
# magazines + tea tray on bench / side table
for i in range(3):
    box("magazine", (BX - 0.05, -1.02 + i * 0.012, 0.585 + i * 0.012), (0.30, 0.42, 0.012),
        mat("magazine cover", ["#a33327", "#2c6e6a", "#e0cda0"][i], .6), rot=(0, 0, R.uniform(-0.25, 0.25)))
lathe("side table top", 3.95, -2.45, 0.52, [(0.001, 0), (0.30, 0), (0.32, 0.03)], BRASS)
cyl("side table leg", (3.95, -2.45, 0.27), 0.028, 0.52, IRON)
cyl("side table foot", (3.95, -2.45, 0.025), 0.20, 0.05, IRON)
def tea_glass(x, y, z):
    lathe("tea glass", x, y, z, [(0.022, 0), (0.034, 0.02), (0.030, 0.07), (0.036, 0.105)],
          mat("amber tea", "#b85c1e", .15, emit=0.25))
    cyl("tea glass rim", (x, y, z + 0.108), 0.036, 0.008, BRASS)
tea_glass(3.85, -2.52, 0.555); tea_glass(4.06, -2.36, 0.555)
lathe("teapot", 3.97, -2.44, 0.555, [(0.001, 0), (0.055, 0.01), (0.075, 0.06), (0.05, 0.11), (0.02, 0.13)], CHROME)
rod("teapot spout", (4.03, -2.44, 0.63), (4.13, -2.44, 0.71), 0.011, CHROME)
# coat stand FG right with cap + jacket-ish drape
rod("coat stand", (4.15, -3.05, 0), (4.15, -3.05, 1.82), 0.028, WOODD)
cyl("coat stand base", (4.15, -3.05, 0.03), 0.22, 0.06, IRON)
for i in range(4):
    a = i * math.pi / 2 + 0.5
    rod("coat hook", (4.15, -3.05, 1.68), (4.15 + 0.24 * math.cos(a), -3.05 + 0.24 * math.sin(a), 1.80), 0.014, BRASS)
ball("cap on stand", (3.96, -2.90, 1.74), 0.115, mat("cap cloth", "#a33327", .9, noise=50), sc=(1, 1, 0.55))
box("cap brim", (3.84, -2.82, 1.70), (0.16, 0.13, 0.02), mat("cap cloth", "#8a2a20", .9), bev=0.01, rot=(0.15, 0, 0.6))
box("jacket on stand", (4.28, -3.18, 1.18), (0.30, 0.16, 0.85), mat("jacket cloth", "#31456b", .95, noise=55), bev=0.08, rot=(0.05, 0, 0.08))

# ---------------------------------------------------------------- posters / clock / wall dressing
def poster(n, loc, w, h, file, rot):
    box(n + " frame", loc, (w + 0.07, 0.045, h + 0.07) if rot[2] == 0 else (0.045, w + 0.07, h + 0.07), WOODD, bev=0.012)
    off = 0.028
    ploc = (loc[0] - off, loc[1], loc[2]) if rot[2] != 0 else (loc[0], loc[1] - off, loc[2])
    plane(n, ploc, (w, h), imat(n + " print", file, .62, bump=.06), rot=rot)
poster("hairstyle poster شنو بغيتي", (RW - 0.04, 0.95, 2.18), 0.92, 1.18, "poster_hair.jpg", (math.pi / 2, 0, -math.pi / 2))
poster("price poster الثمن", (RW - 0.04, -0.55, 2.12), 0.78, 1.05, "poster_price.jpg", (math.pi / 2, 0, -math.pi / 2))
poster("football poster ديما مغرب", (RW - 0.04, -1.85, 2.05), 0.62, 0.82, "poster_ball.jpg", (math.pi / 2, 0, -math.pi / 2))
poster("price poster by mirrors", (-3.95, BW - 0.04, 2.05), 0.66, 0.88, "poster_price.jpg", (math.pi / 2, 0, 0))
# wall clock on back wall right
cyl("clock rim", (3.85, BW - 0.06, 2.78), 0.27, 0.055, WOODD, rot=(math.pi / 2, 0, 0))
cyl("clock face", (3.85, BW - 0.095, 2.78), 0.24, 0.02, WHITE, rot=(math.pi / 2, 0, 0))
for i in range(12):
    a = i * math.pi / 6
    ball("clock tick", (3.85 + 0.20 * math.sin(a), BW - 0.11, 2.78 + 0.20 * math.cos(a)), 0.012, IRON)
rod("clock hour hand", (3.85, BW - 0.115, 2.78), (3.76, BW - 0.115, 2.89), 0.011, IRON)
rod("clock minute hand", (3.85, BW - 0.115, 2.78), (3.98, BW - 0.115, 2.94), 0.008, IRON)
# hanging plant FG left + floor plant
plant(-3.95, -2.75, 0, 2.1)
rod("hanging planter cord", (-3.55, -1.9, CEIL), (-3.55, -1.9, 2.78), 0.008, IRON)
lathe("hanging planter", -3.55, -1.9, 2.52, [(0.02, 0), (0.15, 0.05), (0.19, 0.22), (0.20, 0.26)], TERRA)
for i in range(14):
    a = R.uniform(0, 6.28); ln = R.uniform(0.25, 0.6)
    rod("trailing vine", (-3.55 + 0.16 * math.cos(a), -1.9 + 0.16 * math.sin(a), 2.72),
        (-3.55 + 0.30 * math.cos(a), -1.9 + 0.30 * math.sin(a), 2.72 - ln), 0.007, GREEN)
    ball("vine leaf", (-3.55 + 0.30 * math.cos(a), -1.9 + 0.30 * math.sin(a), 2.72 - ln), 0.045, GREEN, sc=(1.4, 0.6, 0.8))
# ceiling fan
rod("fan drop rod", (1.7, -1.5, CEIL), (1.7, -1.5, 3.06), 0.022, IRON)
cyl("fan motor", (1.7, -1.5, 3.0), 0.13, 0.14, BRASS)
for i in range(4):
    a = i * math.pi / 2 + 0.4
    box("fan blade", (1.7 + 0.62 * math.cos(a), -1.5 + 0.62 * math.sin(a), 3.02), (0.95, 0.20, 0.02), WOOD,
        bev=0.01, rot=(0.10, 0, a))
ball("fan light globe", (1.7, -1.5, 2.88), 0.11, mat("frosted globe", "#ffe2b0", .5, emit=1.1))
# front wall behind camera: only for mirror reflections (never camera-visible)
fw = plane("front wall (mirror reflection only)", (0, -4.6, 1.75), (9.2, 3.5), TEALW, rot=(math.pi / 2, 0, math.pi), uvrep=(3, 1.2))
fw.visible_camera = False
for fx in (-2.6, 0.4, 3.0):
    p = plane("front glowing shopfront (reflection)", (fx, -4.55, 1.75), (2.0, 2.3),
              imat("front interior glow", "plaster_cream.jpg", .9, emit=0.10, bump=0), rot=(math.pi / 2, 0, math.pi))
    p.visible_camera = False
    b = box("front window frame (reflection)", (fx, -4.52, 2.95), (2.1, 0.06, 0.1), TEALP); b.visible_camera = False

# ---------------------------------------------------------------- lights (motivated, warm)
def area(n, loc, target, energy, color, size, ysize=None):
    bpy.ops.object.light_add(type="AREA", location=loc); o = bpy.context.object; o.name = n
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    o.data.energy = energy; o.data.color = color
    o.data.shape = "DISK" if ysize is None else "RECTANGLE"; o.data.size = size
    if ysize: o.data.size_y = ysize
    o.visible_glossy = False
    return o
def point(n, loc, energy, color, soft=0.22):
    bpy.ops.object.light_add(type="POINT", location=loc); o = bpy.context.object; o.name = n
    o.data.energy = energy; o.data.color = color; o.data.shadow_soft_size = soft
    return o
def pendant(x, y, ztop=CEIL, drop=0.85, energy=26):
    rod("pendant cord", (x, y, ztop), (x, y, ztop - drop), 0.008, IRON)
    lathe("enamel pendant shade", x, y, ztop - drop - 0.20,
          [(0.20, 0.0), (0.205, 0.03), (0.10, 0.17), (0.035, 0.22), (0.035, 0.26)], SHADE)
    ball("pendant bulb", (x, y, ztop - drop - 0.22), 0.045, BULB)
    point("warm pendant light", (x, y, ztop - drop - 0.30), energy, (1.0, 0.62, 0.32), 0.10)
pendant(-2.4, 0.9, drop=0.80, energy=30)
pendant(0.9, 0.7, drop=0.95, energy=30)
pendant(3.1, -1.3, drop=0.75, energy=22)
pendant(-3.3, -2.3, drop=0.65, energy=16)   # FG practical, top-left frame edge
# late-afternoon daylight raking in from shop window (left), cool-warm contrast
area("window daylight", (LW - 0.35, WY, 2.35), (1.6, 0.2, 0.35), 850, (1.0, 0.80, 0.58), 2.7, 2.2)
area("window sky fill", (LW - 0.4, WY - 0.4, 2.9), (0.5, 1.2, 1.2), 260, (0.62, 0.78, 0.92), 2.4, 1.8)
# mirror-station warmth + bench practical + gentle camera-side fill so 2D cast lane reads
point("mirror bulbs glow", (STATIONS[1], 2.55, 2.15), 20, (1.0, 0.68, 0.38), 0.06)
point("bench warm pool", (3.7, 0.2, 2.5), 15, (1.0, 0.66, 0.36), 0.10)
point("soft frontal fill (cast lane)", (-0.4, -4.3, 2.9), 55, (1.0, 0.82, 0.64), 0.15)
bpy.ops.object.light_add(type="SUN", location=(-6, -1, 6)); sun = bpy.context.object
sun.name = "low sun through window"; sun.data.energy = 2.6; sun.data.color = (1.0, 0.78, 0.55)
sun.data.angle = math.radians(2.2)
sun.rotation_euler = (Vector((2.2, 0.6, 0.2)) - Vector((-6, -1, 6))).to_track_quat("-Z", "Y").to_euler()
sun.visible_glossy = False  # keep raking shadows, no sun disc in mirrors

# ---------------------------------------------------------------- cameras + anchors
VIEWS = {
    "wide":           ((-0.95, -7.75, 1.92), (0.35, 2.6, 1.20), 27, (1920, 1080)),
    "medium":         ((-2.05, -3.55, 1.68), (0.85, 2.5, 1.12), 36, (1920, 1080)),
    "close":          ((0.30, -0.75, 1.52), (1.85, 2.7, 1.20), 42, (1920, 1080)),
    "portrait":       ((-0.25, -4.95, 1.86), (0.35, 2.6, 1.42), 38, (1080, 1920)),
    "portrait_close": ((-0.15, -1.85, 1.62), (0.75, 2.6, 1.22), 38, (1080, 1920)),
}
MARKS = {
    "sign_center": (-0.45, BW - 0.11, 3.0),
    "mirror_L": (STATIONS[0], BW - 0.05, 2.0), "mirror_C": (STATIONS[1], BW - 0.05, 2.0),
    "mirror_R": (STATIONS[2], BW - 0.05, 2.0),
    "chair_L_seat": SEATS[0], "chair_C_seat": SEATS[1], "chair_R_seat": SEATS[2],
    "bench_seat_near": (BX - 0.05, -1.35, 0.57), "bench_seat_mid": (BX - 0.05, 0.05, 0.57),
    "bench_seat_far": (BX - 0.05, 1.45, 0.57),
    "queue_stand_1": (2.55, -0.55, 0), "queue_stand_2": (1.55, -1.45, 0), "queue_stand_3": (0.45, -2.25, 0),
    "barber_stand_C": (-1.25, 1.75, 0), "barber_stand_R": (1.05, 1.70, 0),
    "aisle_stand_near": (0.10, -1.60, 0), "aisle_stand_mid": (0.20, -0.40, 0), "aisle_stand_far": (0.10, 0.80, 0),
    "floor_back_L": (-3.6, 2.55, 0), "floor_back_C": (-0.45, 2.55, 0), "floor_back_R": (3.2, 2.55, 0),
    "floor_fg_L": (-3.4, -2.9, 0), "floor_fg_C": (-0.15, -2.95, 0), "floor_fg_R": (3.1, -2.9, 0),
    "window_center": (LW + 0.05, WY, 1.95), "barber_pole": (pole_x, pole_y, 2.08),
    "counter_top_C": (-0.45, 2.80, 0.91), "price_poster": (RW - 0.08, -0.55, 2.12),
}
cams = {}
for n, (loc, trg, lens, sz) in VIEWS.items():
    bpy.ops.object.camera_add(location=loc); cam = bpy.context.object
    cam.name = "Houma barbershop · " + n
    cam.rotation_euler = (Vector(trg) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "PERSP"; cam.data.lens = lens; cam.data.sensor_width = 36; cam.data.sensor_fit = "AUTO"
    cam.data.clip_start = 0.05; cam.data.clip_end = 60
    cams[n] = cam
# character scale: pixel height of a 1.70 m figure standing at each anchor depth
SCALE_SPOTS = ["queue_stand_1", "queue_stand_2", "queue_stand_3", "barber_stand_C", "floor_fg_C", "floor_back_C", "aisle_stand_near", "aisle_stand_mid", "aisle_stand_far"]
anchors = {}
for n, cam in cams.items():
    scene.camera = cam; scene.render.resolution_x, scene.render.resolution_y = VIEWS[n][3]
    bpy.context.view_layer.update()
    def screen(p):
        v = world_to_camera_view(scene, cam, Vector(p)); return [round(v.x, 5), round(1 - v.y, 5)]
    entry = {k: screen(v) for k, v in MARKS.items()}
    entry["_camera"] = {"location": list(VIEWS[n][0]), "target": list(VIEWS[n][1]),
                        "lens_mm": VIEWS[n][2], "resolution": list(VIEWS[n][3])}
    entry["_scale_px_per_1m70"] = {}
    for spot in SCALE_SPOTS:
        fx, fy, _ = MARKS[spot]
        foot, head = screen((fx, fy, 0)), screen((fx, fy, 1.70))
        entry["_scale_px_per_1m70"][spot] = {
            "foot_uv": foot, "head_uv": head,
            "height_px": round(abs(foot[1] - head[1]) * VIEWS[n][3][1], 1),
            "px_per_metre": round(abs(foot[1] - head[1]) * VIEWS[n][3][1] / 1.70, 1)}
    anchors[n] = entry
scene.camera = cams["wide"]; scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene["houma_barbershop"] = "الطابور ديال الحلاق — editable procedural set; rebuild: build_barbershop.py (see README.md)"
OUT.mkdir(parents=True, exist_ok=True)
import json
(OUT / "anchors.json").write_text(json.dumps(anchors, indent=1, ensure_ascii=False))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "barbershop.blend"))
print(f"objects={len(bpy.data.objects)} materials={len(bpy.data.materials)} anchors -> {OUT/'anchors.json'}")

log = {}
if "--no-render" not in ARGS:
    for name in PLATES:
        if name not in VIEWS: print("unknown plate", name); continue
        scene.camera = cams[name]
        scene.render.resolution_x, scene.render.resolution_y = VIEWS[name][3]
        scene.render.filepath = str(OUT / f"barbershop_{name}.png")
        t0 = time.time(); bpy.ops.render.render(write_still=True); dt = time.time() - t0
        log[name] = {"seconds": round(dt, 1), "samples": SAMPLES, "pct": PCT,
                     "resolution": list(VIEWS[name][3]), "denoiser": None}
        print(f"PLATE {name} {VIEWS[name][3]} samples={SAMPLES} pct={PCT} {dt:.1f}s")
    (OUT / "render_log.json").write_text(json.dumps(log, indent=1))
print("DONE")
