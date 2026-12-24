#!/usr/bin/env python3
"""Structured-scene documentary-graphics renderer (media-studio template v1).

scene.json -> vertical MP4. Original code, evolved from the internal
moroccan-curiosity pilot renderer (05-production/render.py). No code/assets
copied from the Build-Up / Viral Shorts kits (neither carries a license;
ideas only: beat structure, pop-in labels, one visual idea per beat).

Stack: Python stdlib + Pillow (libraqm for Arabic shaping/RTL) + ffmpeg.
No installs, no paid services, no manual external generation queues,
no 3D humans. Honest label: animated documentary graphics.

Usage:
  python3 render.py scene.json out.mp4 [--width 1080 --height 1920 --fps 30]
  python3 render.py scene.json --validate-only
  python3 render.py legacy-beats.json out.mp4      # old pilot format auto-upgraded

Outputs (next to out.mp4, never into the source folder):
  out.mp4 (atomic: written as out.part.mp4, renamed on success)
  captions.srt, narration.txt, render-report.json

Voice: set audio.voice_file to a narration wav/mp3 (relative to scene.json).
A set-but-missing voice file is a hard ERROR (the pilot silently fell back
to music; that false-success is fixed here). No voice = synthesized music
bed + SFX only, and the report says PLACEHOLDER. Never a fake voice.
"""
import argparse, hashlib, json, math, os, random, shutil, subprocess, sys, time
try:  # Pillow is optional: --validate-only is stdlib-only.
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
except ImportError:  # rendering checks this and exits with a clear error
    Image = ImageDraw = ImageFont = ImageFilter = None

TYPES = {"hook", "title", "statement", "map", "path", "process", "fognet",
         "chart", "bignum", "timeline", "comparison", "document", "outro"}
TRANSITIONS = {"cut", "crossfade", "slide", "wipe"}
SFX_KINDS = {"pop", "whoosh", "ding", "thud", "tick"}
OVERSCAN = 1.14  # visual layer rendered larger; camera crops into it

DEFAULT_PALETTE = {
    "ink": "#0a1a20", "teal": "#125c68", "water": "#40c4d6",
    "sand": "#f0cd96", "paper": "#f7f3e9", "orange": "#ee8234",
    "muted": "#a8c4c8",
}
FONT_CANDIDATES = {
    "ar_bold": ["/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"],
    "ar_reg": ["/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"],
    "en_bold": ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
}


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def clamp01(t):
    return max(0.0, min(1.0, t))


# ---------------------------------------------------------------- config ----
def upgrade_legacy(cfg):
    """Pilot beats.json -> scene v1 (in memory)."""
    scenes = []
    for b in cfg["beats"]:
        data = {k: b[k] for k in ("bars", "events", "stage") if k in b}
        scenes.append({
            "id": b["id"], "type": b["type"], "duration": b["duration"],
            "kicker": b.get("kicker", ""), "headline": b.get("headline", ""),
            "sub": b.get("sub", ""), "narration": b.get("narration", ""),
            "caption": b.get("caption", ""), "data": data,
        })
    return {
        "schema_version": 1, "title": cfg.get("title", ""),
        "channel": cfg.get("channel_placeholder", ""),
        "format": {"width": cfg.get("width", 720),
                   "height": cfg.get("height", 1280), "fps": cfg.get("fps", 30)},
        "audio": {"voice_file": cfg.get("voice_file"),
                  "music": {"mode": "synth_pad" if cfg.get("music", True) else "none"}},
        "scenes": scenes,
    }


def validate(cfg):
    """Return (errors, warnings). Clear messages; no silent fallbacks."""
    err, warn = [], []
    if cfg.get("schema_version") != 1:
        err.append(f"schema_version must be 1, got {cfg.get('schema_version')!r}")
    fmt = cfg.get("format", {})
    for k in ("width", "height", "fps"):
        if not isinstance(fmt.get(k), (int, float)) or fmt[k] <= 0:
            err.append(f"format.{k} must be a positive number")
    if fmt.get("width", 0) % 2 or fmt.get("height", 0) % 2:
        err.append("format width/height must be even (yuv420p)")
    scenes = cfg.get("scenes")
    if not scenes:
        err.append("scenes must be a non-empty list")
        return err, warn
    seen = set()
    for i, s in enumerate(scenes):
        sid = s.get("id", f"#{i}")
        if sid in seen:
            err.append(f"duplicate scene id {sid!r}")
        seen.add(sid)
        if s.get("type") not in TYPES:
            err.append(f"{sid}: unknown type {s.get('type')!r} (known: {sorted(TYPES)})")
        d = s.get("duration")
        if not isinstance(d, (int, float)) or d <= 0:
            err.append(f"{sid}: duration must be > 0")
            continue
        tr = s.get("transition", {})
        if tr.get("kind", "crossfade") not in TRANSITIONS:
            err.append(f"{sid}: transition.kind must be one of {sorted(TRANSITIONS)}")
        if tr.get("duration", 0.35) > d / 2:
            err.append(f"{sid}: transition longer than half the scene")
        cam = s.get("camera", {})
        for k in ("zoom_from", "zoom_to"):
            if k in cam and not (1.0 <= cam[k] <= OVERSCAN):
                err.append(f"{sid}: camera.{k} must be within [1.0, {OVERSCAN}]")
        data = s.get("data", {})
        if s.get("type") == "chart" and not data.get("bars"):
            err.append(f"{sid}: chart needs data.bars [[label, value, unit], ...]")
        if s.get("type") == "timeline" and not data.get("events"):
            err.append(f"{sid}: timeline needs data.events [[when, what], ...]")
        if s.get("type") == "comparison" and len(data.get("cards", [])) != 2:
            err.append(f"{sid}: comparison needs exactly 2 data.cards")
        if s.get("type") == "document" and not data.get("lines"):
            err.append(f"{sid}: document needs data.lines")
        if s.get("type") == "process" and not data.get("nodes"):
            err.append(f"{sid}: process needs data.nodes [label, ...]")
        if not s.get("caption"):
            warn.append(f"{sid}: no caption (burned caption + SRT will be empty)")
        words = len(s.get("narration", "").split())
        if words:
            wpm = words / d * 60
            if wpm > 175:
                warn.append(f"{sid}: narration {wpm:.0f} wpm — rushed; lengthen scene or cut words")
            elif wpm < 65:
                warn.append(f"{sid}: narration {wpm:.0f} wpm — long pauses likely")
        if len(s.get("caption", "")) > 64:
            warn.append(f"{sid}: caption {len(s['caption'])} chars — will shrink to fit, consider shortening")
    audio = cfg.get("audio", {})
    for fx in audio.get("sfx", []):
        if fx.get("kind") not in SFX_KINDS:
            err.append(f"audio.sfx: unknown kind {fx.get('kind')!r} (known: {sorted(SFX_KINDS)})")
        if fx.get("scene") and fx["scene"] not in seen:
            err.append(f"audio.sfx: unknown scene {fx['scene']!r}")
    return err, warn


# ---------------------------------------------------------------- canvas ----
class Canvas:
    """One drawing surface in 720x1280 design units, scaled to pixels."""

    def __init__(self, w, h, palette):
        self.W, self.H = w, h
        self.S = w / 720.0
        self.pal = palette
        self._fonts = {}
        self._bg = None
        self._fog = None
        rng = random.Random(42)
        self._fog_pts = [(rng.random(), rng.random(), rng.uniform(30, 110))
                         for _ in range(46)]

    def u(self, v):
        return v * self.S

    def font(self, kind, size):
        key = (kind, round(size * self.S))
        if key not in self._fonts:
            path = next((p for p in FONT_CANDIDATES[kind] if os.path.exists(p)), None)
            if not path:
                raise SystemExit(f"missing font for {kind}: {FONT_CANDIDATES[kind]}")
            self._fonts[key] = ImageFont.truetype(path, max(8, round(size * self.S)))
        return self._fonts[key]

    # Noto Sans Arabic has no Latin letters and lacks ² — / + % (verified
    # against its cmap): those words fall back to DejaVu instead of tofu.
    FALLBACK_CHARS = set("²—/+%")

    def word_font(self, word, f):
        if any(ch.isascii() and ch.isalpha() for ch in word) or \
                any(ch in self.FALLBACK_CHARS for ch in word):
            return self.font("en_bold", f.size / self.S)
        return f

    def text(self, d, xy, s, f, fill=None, anchor="mm", rtl=True, spacing=6):
        fill = fill or self.pal["paper"]
        if rtl and any(self.word_font(w, f) is not f
                       for line in s.split("\n") for w in line.split()):
            lines = s.split("\n")
            line_h = f.size * 1.45
            y = xy[1] - line_h * (len(lines) - 1) / 2
            for line in lines:
                words = line.split()
                widths = [d.textlength(w, font=self.word_font(w, f),
                                        direction="rtl", language="ar")
                          for w in words]
                total = sum(widths) + self.u(10) * max(0, len(words) - 1)
                x = {"mm": xy[0] + total / 2, "rm": xy[0],
                     "lm": xy[0] + total}.get(anchor, xy[0] + total / 2)
                for w, ww in zip(words, widths):
                    d.text((x, y), w, font=self.word_font(w, f), fill=fill,
                           anchor="rm", direction="rtl", language="ar")
                    x -= ww + self.u(10)
                y += line_h
            return
        d.multiline_text(xy, s, font=f, fill=fill,
                         anchor=anchor, align="center", spacing=self.u(spacing),
                         direction="rtl" if rtl else "ltr",
                         language="ar" if rtl else "en")

    def text_fade(self, img, xy, s, f, fill, alpha, rtl=True, spacing=10):
        """Draw text with real alpha (headline/sub entrance animation)."""
        if alpha >= 0.999:
            self.text(ImageDraw.Draw(img, "RGBA"), xy, s, f, fill, rtl=rtl, spacing=spacing)
            return
        if alpha <= 0.01:
            return
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        self.text(ImageDraw.Draw(layer, "RGBA"), xy, s, f, fill + (255,),
                  rtl=rtl, spacing=spacing)
        a = layer.getchannel("A").point(lambda v: int(v * alpha))
        layer.putalpha(a)
        img.alpha_composite(layer)

    def background(self, img, t, parallax=0.0):
        """Gradient + ridge silhouettes + drifting fog (parallax plane)."""
        W, H, u = self.W, self.H, self.u
        if self._bg is None:
            base = Image.new("RGBA", (W, H), self.pal["ink"] + (255,))
            bd = ImageDraw.Draw(base)
            top, bot = (8, 22, 30), (16, 64, 78)
            for y in range(H):
                f = y / H
                bd.line([(0, y), (W, y)],
                        fill=tuple(int(top[i] + (bot[i] - top[i]) * f) for i in range(3)))
            for layer, (b, amp, col) in enumerate([(0.66, 60, (13, 48, 60)),
                                                   (0.74, 44, (9, 34, 44))]):
                pts = [(x, H * b - math.sin(x / W * 5.2 + layer * 2) * u(amp)
                        - math.sin(x / W * 11 + layer) * u(14))
                       for x in range(0, W + 40, 40)]
                bd.polygon(pts + [(W, H), (0, H)], fill=col)
            self._bg = base
            fog = Image.new("RGBA", (W * 2, H), (0, 0, 0, 0))
            fd = ImageDraw.Draw(fog)
            for fx, fy, r in self._fog_pts:
                for rep in (0, W):
                    x, y = fx * W + rep, (0.18 + fy * 0.5) * H
                    fd.ellipse([x - u(r), y - u(r * .32), x + u(r), y + u(r * .32)],
                               fill=(220, 240, 244, 26))
            self._fog = fog.filter(ImageFilter.GaussianBlur(u(18)))
        img.alpha_composite(self._bg)
        off = int((t * 14 * self.S + parallax * u(90)) % W)
        img.alpha_composite(self._fog.crop((off, 0, off + W, H)))


# ------------------------------------------------------------- diagrams -----
# Each draw_* takes the visual Canvas (overscanned), a draw handle, the scene
# and local time t. Foreground text/captions are drawn separately, fixed.

def draw_map(c, d, scene, t):
    """Schematic map: polygon + markers from data (defaults: Morocco sketch).
    Always labelled schematic on screen — never pass it off as surveyed."""
    data = scene.get("data", {})
    pts = data.get("polygon", [(0.30, 0.32), (0.38, 0.27), (0.52, 0.26), (0.64, 0.29),
                               (0.71, 0.36), (0.65, 0.45), (0.71, 0.54), (0.63, 0.63),
                               (0.53, 0.69), (0.46, 0.78), (0.39, 0.72), (0.34, 0.62),
                               (0.29, 0.52), (0.28, 0.41)])
    cx, cy, sc = c.W / 2, c.u(700), c.u(560)
    poly = [(cx + (x - .5) * sc, cy + (y - .52) * sc * 1.15) for x, y in pts]
    grow = ease(t / 0.8)
    if grow < 1:  # outline draws itself in, then fill fades via second pass
        n = max(2, int(len(poly) * grow))
        d.line(poly[:n], fill=c.pal["sand"], width=max(2, int(c.u(4))), joint="curve")
    else:
        d.polygon(poly, fill=(196, 138, 74), outline=c.pal["sand"],
                  width=max(2, int(c.u(4))))
    if data.get("ocean_label", "المحيط\nالأطلسي"):
        c.text(d, (cx - c.u(215), cy - c.u(60)), data.get("ocean_label", "المحيط\nالأطلسي"),
               c.font("ar_reg", 26), c.pal["water"])
    markers = data.get("markers", [{"x": -105, "y": 100, "label": "سيدي إفني"}])
    for i, m in enumerate(markers):
        if t < 0.7 + i * 0.5:
            continue
        mx, my = cx + c.u(m.get("x", 0)), cy + c.u(m.get("y", 0))
        r = c.u(10) + math.sin(t * 4 + i) * c.u(3)
        d.ellipse([mx - r * 2.2, my - r * 2.2, mx + r * 2.2, my + r * 2.2],
                  outline=c.pal["orange"], width=max(2, int(c.u(4))))
        d.ellipse([mx - c.u(9), my - c.u(9), mx + c.u(9), my + c.u(9)],
                  fill=c.pal["orange"])
        if m.get("label"):
            c.text(d, (mx + c.u(70), my - c.u(6)), m["label"],
                   c.font("ar_bold", 28), c.pal["paper"])
    c.text(d, (c.W / 2, c.u(900)), data.get("note", "خريطة توضيحية — ماشي بمقياس دقيق"),
           c.font("ar_reg", 20), c.pal["muted"])


def draw_fognet(c, d, scene, t):
    """Pilot's fog-net process diagram (stage 1: fog->net, 2: +tank/houses)."""
    stage = scene.get("data", {}).get("stage", 1)
    u, W, H = c.u, c.W, c.H
    gy = u(795)
    d.polygon([(0, gy + u(120)), (W * 0.55, gy - u(190)), (W, gy + u(120)),
               (W, H), (0, H)], fill=(12, 40, 50))
    nx, ny = W * 0.46, gy - u(150)
    for i in range(26):
        fx = ((i / 26) + t * 0.07) % 1.0
        x, y = fx * nx, ny - u(90) + ((i * 37) % 180) * c.S + math.sin(t * 2 + i) * u(8)
        d.ellipse([x - u(16), y - u(7), x + u(16), y + u(7)], fill=(225, 242, 246, 150))
    nw, nh = u(190), u(210)
    for sx in (nx - nw / 2, nx + nw / 2):
        d.line([(sx, ny + nh / 2), (sx, ny - nh / 2)], fill=c.pal["sand"],
               width=max(3, int(u(9))))
    for i in range(9):
        x = nx - nw / 2 + i * nw / 8
        d.line([(x, ny - nh / 2), (x, ny + nh / 2)], fill=(200, 230, 235),
               width=max(1, int(u(2))))
    for i in range(11):
        y = ny - nh / 2 + i * nh / 10
        d.line([(nx - nw / 2, y), (nx + nw / 2, y)], fill=(200, 230, 235),
               width=max(1, int(u(2))))
    if stage >= 2:
        for i in range(14):
            ph = ((t * 0.55) + (i / 14)) % 1.0
            x = nx - nw / 2 + ((i * 53) % int(nw))
            y = ny + nh / 2 + ph * u(120)
            d.ellipse([x - u(5), y - u(8), x + u(5), y + u(8)], fill=c.pal["water"])
        tx, ty = nx + u(150), gy - u(10)
        d.rounded_rectangle([tx - u(62), ty - u(52), tx + u(62), ty + u(52)],
                            radius=u(14), fill=c.pal["teal"], outline=c.pal["water"],
                            width=max(2, int(u(4))))
        lvl = clamp01(t / 6)
        d.rectangle([tx - u(54), ty + u(44) - lvl * u(88), tx + u(54), ty + u(44)],
                    fill=c.pal["water"])
        c.text(d, (tx, ty), "خزان", c.font("ar_bold", 26), c.pal["paper"])
        hx, hy = W * 0.76, gy + u(88)
        for i in range(16):
            ph = ((i / 16) + t * 0.12) % 1.0
            x, y = tx + ph * (hx - tx), ty + u(52) + ph * (hy - (ty + u(52)))
            d.ellipse([x - u(6), y - u(6), x + u(6), y + u(6)], fill=c.pal["water"])
        draw_houses(c, d, hx - u(66), hy, 3, u(64), u(48), u(42))


def draw_houses(c, d, x0, y, n, step, w, h):
    for k in range(n):
        bx = x0 + k * step
        d.rectangle([bx, y, bx + w, y + h], fill=c.pal["sand"])
        d.polygon([(bx - c.u(6), y), (bx + w / 2, y - h * 0.65), (bx + w + c.u(6), y)],
                  fill=c.pal["orange"])
        d.rectangle([bx + w * 0.37, y + h * 0.43, bx + w * 0.63, y + h], fill=c.pal["ink"])


def draw_path(c, d, scene, t):
    data = scene.get("data", {})
    pts = []
    for i in range(101):
        f = i / 100
        pts.append((c.u(90) + f * (c.W - c.u(180)),
                    c.u(860) - f * c.u(190) + math.sin(f * 9) * c.u(46)))
    upto = int(clamp01(t / 5) * 100)
    for i in range(0, upto, 2):
        x, y = pts[i]
        d.ellipse([x - c.u(5), y - c.u(5), x + c.u(5), y + c.u(5)], fill=c.pal["sand"])
    if upto > 2:
        x, y = pts[min(upto, 100)]
        d.ellipse([x - c.u(13), y - c.u(13), x + c.u(13), y + c.u(13)],
                  fill=c.pal["orange"])
        c.text(d, (min(x, c.W - c.u(115)), y - c.u(48)),
               data.get("mid_label", "ساعات ديال المشي"),
               c.font("ar_bold", 28), c.pal["paper"])
    c.text(d, (c.u(120), c.u(910)), data.get("from_label", "الدار"),
           c.font("ar_bold", 26), c.pal["muted"])
    c.text(d, (c.W - c.u(120), c.u(640)), data.get("to_label", "البير"),
           c.font("ar_bold", 26), c.pal["water"])


def draw_process(c, d, scene, t):
    """Generic labelled flow: nodes pop in sequence, particles travel links.
    This is the generalisation of fognet for other topics."""
    nodes = scene.get("data", {}).get("nodes", [])
    n = len(nodes)
    y = c.u(760)
    xs = [c.W * (0.85 - 0.7 * i / max(1, n - 1)) if n > 1 else c.W / 2
          for i in range(n)]  # RTL: first node on the right
    for i in range(n - 1):
        a = ease((t - 0.55 - i * 0.55) / 0.5)
        if a <= 0:
            continue
        x0, x1 = xs[i], xs[i + 1]
        d.line([(x0, y), (x0 + (x1 - x0) * a, y)], fill=c.pal["water"],
               width=max(2, int(c.u(5))))
        for k in range(3):
            ph = ((t * 0.35) + k / 3) % 1.0
            px = x0 + (x1 - x0) * ph
            d.ellipse([px - c.u(6), y - c.u(6), px + c.u(6), y + c.u(6)],
                      fill=c.pal["water"])
    for i, label in enumerate(nodes):
        a = ease((t - 0.3 - i * 0.55) / 0.45)
        if a <= 0:
            continue
        r = c.u(58) * (0.6 + 0.4 * a)
        col = [c.pal["water"], c.pal["orange"], c.pal["sand"], c.pal["teal"]][i % 4]
        d.ellipse([xs[i] - r, y - r, xs[i] + r, y + r], fill=col,
                  outline=c.pal["paper"], width=max(2, int(c.u(3))))
        c.text(d, (xs[i], y + c.u(105)), label, c.font("ar_bold", 27), c.pal["paper"])
        c.text(d, (xs[i], y), str(i + 1), c.font("en_bold", 34),
               c.pal["ink"], rtl=False)


def draw_chart(c, d, scene, t):
    data = scene.get("data", {})
    bars = data["bars"]
    scale = data.get("scale", "log")
    mx = max(b[1] for b in bars)
    y = c.u(545)
    for i, (label, val, unit) in enumerate(bars):
        a = ease((t - 0.4 - i * 0.5) / 0.9)
        c.text(d, (c.W - c.u(60), y), label, c.font("ar_bold", 30),
               c.pal["paper"], anchor="rm")
        frac = (0.25 + 0.75 * math.log10(max(val, 1)) / math.log10(mx)
                if scale == "log" and mx > 1 else val / mx)
        bw = (c.W - c.u(330)) * a * frac  # reserve room for value label
        if bw > 4:
            d.rounded_rectangle([c.u(60), y + c.u(28), c.u(60) + bw, y + c.u(72)],
                                radius=c.u(12),
                                fill=[c.pal["water"], c.pal["orange"], c.pal["sand"]][i % 3])
        c.text(d, (c.u(60) + bw + c.u(14), y + c.u(50)), f"{int(val * a):,} {unit}",
               c.font("ar_bold", 30), c.pal["paper"], anchor="lm")
        y += c.u(132)
    note = data.get("note", "المقياس لوغاريتمي باش يبانو الأرقام كاملين"
                    if scale == "log" else "")
    if note:
        c.text(d, (c.W / 2, y + c.u(6)), note, c.font("ar_reg", 20), c.pal["muted"])


def draw_timeline(c, d, scene, t):
    events = scene.get("data", {})["events"]
    x, y0, y1 = c.W - c.u(130), c.u(575), c.u(895)
    d.line([(x, y0), (x, y1)], fill=c.pal["muted"], width=max(2, int(c.u(5))))
    for i, (when, what) in enumerate(events):
        a = ease((t - 0.4 - i * 0.9) / 0.6)
        if a <= 0:
            continue
        y = y0 + i * (y1 - y0) / max(1, len(events) - 1)
        r = c.u(16) * a
        d.ellipse([x - r, y - r, x + r, y + r], fill=c.pal["orange"])
        c.text(d, (x - c.u(44), y - c.u(24)), when, c.font("ar_bold", 30),
               c.pal["sand"], anchor="rm")
        c.text(d, (x - c.u(44), y + c.u(26)), what, c.font("ar_reg", 29),
               c.pal["paper"], anchor="rm")


def draw_comparison(c, d, scene, t):
    cards = scene.get("data", {})["cards"]  # [{title, lines:[..], accent}]
    for i, card in enumerate(cards):
        a = ease((t - 0.3 - i * 0.7) / 0.55)
        if a <= 0:
            continue
        cx = c.W * (0.72 if i == 0 else 0.28)  # first card right (RTL)
        w, h = c.u(300), c.u(340)
        y0 = c.u(560) + (1 - a) * c.u(50)
        accent = hex_rgb(card["accent"]) if card.get("accent") else \
            [c.pal["water"], c.pal["orange"]][i]
        d.rounded_rectangle([cx - w / 2, y0, cx + w / 2, y0 + h], radius=c.u(24),
                            fill=(247, 243, 233, int(235 * a)), outline=accent,
                            width=max(2, int(c.u(5))))
        c.text(d, (cx, y0 + c.u(58)), card.get("title", ""),
               c.font("ar_bold", 34), c.pal["ink"])
        yy = y0 + c.u(150)
        for line in card.get("lines", []):
            c.text(d, (cx, yy), line, c.font("ar_reg", 29), (40, 60, 66))
            yy += c.u(66)


def draw_document(c, d, scene, t):
    """Source/document card reveal: lines appear, key line highlighted."""
    data = scene.get("data", {})
    a = ease(t / 0.6)
    w = c.u(560)
    h = c.u(150 + 62 * len(data.get("lines", [])))
    x0, y0 = (c.W - w) / 2, c.u(540) + (1 - a) * c.u(60)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=c.u(18),
                        fill=(247, 243, 233, int(245 * a)))
    d.rectangle([x0, y0, x0 + w, y0 + c.u(64)], fill=c.pal["teal"])
    c.text(d, (c.W / 2, y0 + c.u(32)), data.get("source", "المصدر"),
           c.font("ar_bold", 27), c.pal["paper"])
    yy = y0 + c.u(125)
    for i, line in enumerate(data.get("lines", [])):
        la = ease((t - 0.6 - i * 0.55) / 0.4)
        if la <= 0:
            continue
        if i == data.get("highlight", -1):
            hw = c.u(500) * la
            d.rectangle([c.W / 2 - hw / 2, yy - c.u(26), c.W / 2 + hw / 2, yy + c.u(26)],
                        fill=(238, 130, 52, 110))
        c.text(d, (c.W / 2, yy), line, c.font("ar_reg", 28), (35, 55, 62))
        yy += c.u(62)


VISUALS = {"map": draw_map, "fognet": draw_fognet, "path": draw_path,
           "process": draw_process, "chart": draw_chart,
           "timeline": draw_timeline, "comparison": draw_comparison,
           "document": draw_document}


# ------------------------------------------------------------ foreground ----
class Renderer:
    def __init__(self, cfg, width, height):
        self.cfg = cfg
        pal = dict(DEFAULT_PALETTE)
        pal.update(cfg.get("palette", {}))
        self.pal = {k: hex_rgb(v) for k, v in pal.items()}
        self.fg = Canvas(width, height, self.pal)
        vw = int(width * OVERSCAN) // 2 * 2
        vh = int(height * OVERSCAN) // 2 * 2
        self.vis = Canvas(vw, vh, self.pal)
        self.W, self.H = width, height
        self.warnings = []

    def header(self, img, scene, t):
        c, d = self.fg, ImageDraw.Draw(img, "RGBA")
        c.text(d, (self.W / 2, c.u(64)), self.cfg.get("channel", ""),
               c.font("en_bold", 17), (255, 255, 255, 150), rtl=False)
        pop = 0.7 + 0.3 * ease(t / 0.4)
        kf = c.font("ar_bold", 24)
        kw = max(c.u(240), d.textlength(scene.get("kicker", ""), font=kf,
                                        direction="rtl", language="ar") + c.u(56)) * pop
        d.rounded_rectangle([self.W / 2 - kw / 2, c.u(96), self.W / 2 + kw / 2, c.u(142)],
                            radius=c.u(23), fill=self.pal["orange"])
        c.text(d, (self.W / 2, c.u(119)), scene.get("kicker", ""),
               c.font("ar_bold", 24), self.pal["ink"])

    def headline(self, img, scene, t, y=250, size=64):
        c = self.fg
        a = ease((t - 0.15) / 0.6)
        yy = c.u(y) + (1 - a) * c.u(36)
        c.text_fade(img, (self.W / 2, yy), scene.get("headline", ""),
                    c.font("ar_bold", size), self.pal["paper"], a, spacing=10)
        if scene.get("sub"):
            b = ease((t - 0.55) / 0.6)
            lines = scene.get("headline", "").count("\n") + 1
            sub_y = yy + c.u(lines * size * 0.68 + 36)
            ss = 29
            d0 = ImageDraw.Draw(img)
            while ss > 19 and max(d0.textlength(l, font=c.font("ar_reg", ss),
                    direction="rtl", language="ar")
                    for l in scene["sub"].split("\n")) > self.W - c.u(70):
                ss -= 2
            c.text_fade(img, (self.W / 2, sub_y), scene["sub"],
                        c.font("ar_reg", ss), self.pal["sand"], b, spacing=8)

    def caption(self, img, scene, t, dur):
        """Burned caption with word-progress highlight. Words are never
        dropped: font shrinks to fit <=2 lines (pilot truncated silently).
        Timing is beat-fraction unless scene.word_timings is supplied
        ([{word,start,end}] from a future TTS word-boundary track)."""
        c, d = self.fg, ImageDraw.Draw(img, "RGBA")
        words = scene.get("caption", "").split()
        if not words:
            return
        size = 34
        while size > 20:
            f = c.font("ar_bold", size)
            lines, cur, cur_w = [], [], 0
            max_w = self.W - c.u(130)
            for w in words:
                ww = d.textlength(w, font=c.word_font(w, f), direction="rtl", language="ar") + c.u(12)
                if cur and cur_w + ww > max_w:
                    lines.append(cur)
                    cur, cur_w = [], 0
                cur.append(w)
                cur_w += ww
            if cur:
                lines.append(cur)
            if len(lines) <= 2:
                break
            size -= 2
        if size < 34 and scene["id"] not in self.warnings:
            self.warnings.append(scene["id"])
        timings = scene.get("word_timings")
        if timings:
            done = sum(1 for w in timings if t >= w.get("end", 0))
        else:
            done = int(round(clamp01(t / dur) * len(words)))
        box_h = c.u(118) if len(lines) > 1 else c.u(84)
        y0 = self.H - c.u(210) - box_h
        d.rounded_rectangle([c.u(36), y0, self.W - c.u(36), y0 + box_h],
                            radius=c.u(22), fill=(4, 14, 18, 205))
        d.rectangle([c.u(36), y0, c.u(44), y0 + box_h], fill=self.pal["water"])
        f = c.font("ar_bold", size)
        idx = 0
        for li, line in enumerate(lines):
            widths = [d.textlength(w, font=c.word_font(w, f),
                                    direction="rtl", language="ar")
                      for w in line]
            total_w = sum(widths) + c.u(12) * (len(line) - 1)
            x = self.W / 2 + total_w / 2  # RTL: first word rightmost
            ly = y0 + box_h / 2 + (li - (len(lines) - 1) / 2) * c.u(size * 1.45)
            for w, ww in zip(line, widths):
                col = self.pal["water"] if idx < done else self.pal["paper"]
                c.text(d, (x, ly), w, c.word_font(w, f), col, anchor="rm")
                x -= ww + c.u(12)
                idx += 1
        d.rectangle([c.u(36), self.H - c.u(64), self.W - c.u(36), self.H - c.u(56)],
                    fill=(255, 255, 255, 45))
        d.rectangle([c.u(36), self.H - c.u(64),
                     c.u(36) + (self.W - c.u(72)) * clamp01(t / dur), self.H - c.u(56)],
                    fill=self.pal["orange"])

    def scene_frame(self, scene, t, global_t):
        """One frame: overscanned visual layer (camera crop = zoom/pan,
        fog drifts at its own rate = parallax) + fixed foreground."""
        dur = scene["duration"]
        frac = clamp01(t / dur)
        cam = scene.get("camera", {})
        zoom = cam.get("zoom_from", 1.0) + \
            (cam.get("zoom_to", 1.05) - cam.get("zoom_from", 1.0)) * ease(frac)
        pan_x = cam.get("pan_x", 0) * ease(frac)
        pan_y = cam.get("pan_y", 0) * ease(frac)
        vis = Image.new("RGBA", (self.vis.W, self.vis.H), self.pal["ink"] + (255,))
        self.vis.background(vis, global_t, parallax=pan_x)
        ty = scene["type"]
        d = ImageDraw.Draw(vis, "RGBA")
        if ty in ("hook", "outro"):
            draw_fognet(self.vis, d, {**scene, "data": {"stage": 1 if ty == "hook" else 2}}, t)
        elif ty in VISUALS:
            VISUALS[ty](self.vis, d, scene, t)
        elif ty == "bignum":
            draw_houses(self.vis, d, self.vis.u(110), self.vis.u(760), 5,
                        self.vis.u(105), self.vis.u(72), self.vis.u(62))
        # camera crop
        cw, ch = self.vis.W / zoom, self.vis.H / zoom
        cx = (self.vis.W - cw) / 2 + pan_x * (self.vis.W - cw) / 2
        cy = (self.vis.H - ch) / 2 + pan_y * (self.vis.H - ch) / 2
        img = vis.crop((int(cx), int(cy), int(cx + cw), int(cy + ch))) \
                 .resize((self.W, self.H), Image.LANCZOS)
        # foreground (fixed: text/captions never zoom)
        self.header(img, scene, t)
        if ty == "hook":
            self.headline(img, scene, t, y=330, size=78)
        elif ty == "bignum":
            a = ease(t / 0.7)
            raw = scene.get("headline", "")
            num = "".join(ch for ch in raw if ch.isdigit())
            shown = f"{int(int(num) * a):,}" + raw[len(num):] if num else raw
            self.fg.text(ImageDraw.Draw(img, "RGBA"),
                         (self.W / 2, self.fg.u(430)), shown,
                         self.fg.font("en_bold", int(150 * (0.7 + 0.3 * a))),
                         self.pal["water"], rtl=False)
            if scene.get("sub"):
                ss = 34
                d0 = ImageDraw.Draw(img)
                while ss > 20 and d0.textlength(scene["sub"],
                        font=self.fg.font("ar_reg", ss), direction="rtl",
                        language="ar") > self.W - self.fg.u(70):
                    ss -= 2
                self.fg.text_fade(img, (self.W / 2, self.fg.u(590)), scene["sub"],
                                  self.fg.font("ar_reg", ss), self.pal["paper"],
                                  ease((t - 0.5) / 0.6), spacing=10)
        elif ty in ("title", "statement"):
            self.headline(img, scene, t, y=430, size=72)
        elif ty == "outro":
            self.headline(img, scene, t, y=360, size=64)
        else:
            self.headline(img, scene, t, y=235, size=58)
        self.caption(img, scene, t, dur)
        return img.convert("RGB")

    def frame_at(self, scenes, starts, global_t):
        i = max(j for j, s in enumerate(starts) if global_t >= s)
        scene, t = scenes[i], global_t - starts[i]
        img = self.scene_frame(scene, t, global_t)
        tr = scene.get("transition", {})
        kind, td = tr.get("kind", "crossfade"), tr.get("duration", 0.35)
        if i > 0 and kind != "cut" and t < td:
            prev = scenes[i - 1]
            # previous scene keeps moving past its end during the blend
            prev_img = self.scene_frame(prev, prev["duration"] + t,
                                        starts[i - 1] + prev["duration"] + t)
            a = ease(t / td)
            if kind == "crossfade":
                img = Image.blend(prev_img, img, a)
            elif kind == "slide":  # new scene slides in from the left (RTL flow)
                off = int(self.W * (1 - a))
                base = prev_img.copy()
                base.paste(img.crop((off, 0, self.W, self.H)), (0, 0))
                img = base
            elif kind == "wipe":
                w = int(self.W * a)
                base = prev_img.copy()
                base.paste(img.crop((self.W - w, 0, self.W, self.H)), (self.W - w, 0))
                img = base
        return img


# ----------------------------------------------------------------- audio ----
def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return None


SFX_SRC = {
    "pop": "sine=frequency=520:sample_rate=44100",
    "ding": "sine=frequency=1320:sample_rate=44100",
    "thud": "sine=frequency=90:sample_rate=44100",
    "tick": "sine=frequency=2000:sample_rate=44100",
    "whoosh": "anoisesrc=color=pink:sample_rate=44100:amplitude=0.6",
}
SFX_DUR = {"pop": 0.18, "ding": 0.7, "thud": 0.35, "tick": 0.06, "whoosh": 0.5}


def build_audio(cfg, cfg_dir, total, starts):
    """Return (extra ffmpeg inputs, filter_complex, warnings, voice_status).
    Music: synth pad (original, rights-free) or a licensed file the user
    supplies. SFX: synthesized hooks only — no sample libraries."""
    audio = cfg.get("audio", {})
    inputs, filters, warn = [], [], []
    idx = 1  # input 0 is raw video
    voice_label = music_label = None
    voice_file = audio.get("voice_file")
    if voice_file:
        path = os.path.join(cfg_dir, voice_file)
        if not os.path.exists(path):
            raise SystemExit(f"ERROR: audio.voice_file set but not found: {path} "
                             "(refusing to silently render without voice)")
        vd = probe_duration(path)
        if vd and abs(vd - total) > 0.75:
            warn.append(f"voice duration {vd:.1f}s vs video {total:.1f}s — "
                        "re-time scenes to the voice, do not stretch blindly")
        inputs += ["-i", path]
        filters.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,apad,atrim=0:{total},"
                       f"volume={audio.get('voice_gain_db', 0)}dB[voice]")
        voice_label, idx = "voice", idx + 1
    music = audio.get("music", {"mode": "synth_pad"})
    mode = music.get("mode", "synth_pad")
    if mode == "synth_pad":
        expr = "+".join(f"0.05*sin(2*PI*{fr}*t)*(0.6+0.4*sin(2*PI*0.07*t+{i}))"
                        for i, fr in enumerate([220, 261.63, 329.63, 196]))
        inputs += ["-f", "lavfi", "-i", f"aevalsrc='{expr}':s=44100:d={total}"]
    elif mode == "file":
        path = os.path.join(cfg_dir, music["file"])
        if not os.path.exists(path):
            raise SystemExit(f"ERROR: music file not found: {path}")
        if not music.get("license"):
            warn.append("music file has no license note in scene.json — add one before publishing")
        inputs += ["-stream_loop", "-1", "-i", path]
    elif mode != "none":
        raise SystemExit(f"ERROR: unknown music mode {mode!r}")
    if mode != "none":
        gain = music.get("gain_db", -16 if voice_label else 4)
        filters.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{total},volume={gain}dB,"
                       f"afade=t=in:d=1,afade=t=out:st={max(0, total - 2)}:d=2[music]")
        music_label, idx = "music", idx + 1
    sfx_labels = []
    scene_start = {s["id"]: starts[i] for i, s in enumerate(cfg["scenes"])}
    for n, fx in enumerate(audio.get("sfx", [])):
        at = fx.get("at", scene_start.get(fx.get("scene"), 0) + fx.get("offset", 0))
        dur = SFX_DUR[fx["kind"]]
        inputs += ["-f", "lavfi", "-i", f"{SFX_SRC[fx['kind']]}:duration={dur}"]
        env = f"afade=t=in:d=0.01,afade=t=out:st={max(0.01, dur - 0.08)}:d=0.08"
        if fx["kind"] == "whoosh":
            env = "bandpass=f=900:width_type=o:w=1.2," + env
        filters.append(f"[{idx}:a]{env},aformat=channel_layouts=stereo,volume={fx.get('gain_db', -16)}dB,"
                       f"adelay={int(at * 1000)}|{int(at * 1000)},apad,atrim=0:{total}[sfx{n}]")
        sfx_labels.append(f"sfx{n}")
        idx += 1
    parts = []
    if voice_label and music_label and audio.get("duck_music", True):
        filters.append("[music][voice]sidechaincompress=threshold=0.03:ratio=6:"
                       "attack=20:release=300[mduck]")
        parts = ["voice", "mduck"]
    else:
        parts = [p for p in (voice_label, music_label) if p]
    parts += sfx_labels
    if not parts:
        inputs += ["-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={total}"]
        filters.append(f"[{idx}:a]anull[aout]")
    elif len(parts) == 1:
        filters.append(f"[{parts[0]}]alimiter=limit=0.89[aout]")
    else:
        filters.append("".join(f"[{p}]" for p in parts) +
                       f"amix=inputs={len(parts)}:normalize=0,alimiter=limit=0.89[aout]")
    status = "voice" if voice_label else "PLACEHOLDER (music/SFX only, no narration)"
    return inputs, ";".join(filters), warn, status


# ------------------------------------------------------------------ main ----
def srt_time(s):
    return (f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:"
            f"{s % 60:06.3f}").replace(".", ",")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("scene")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    ap.add_argument("--fps", type=int)
    ap.add_argument("--validate-only", action="store_true")
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--crf", type=int, default=19)
    a = ap.parse_args()

    cfg_dir = os.path.dirname(os.path.abspath(a.scene))
    raw = json.load(open(a.scene, encoding="utf-8"))
    cfg = upgrade_legacy(raw) if "beats" in raw else raw
    errors, warnings = validate(cfg)
    for w in warnings:
        print(f"WARN: {w}")
    if errors:
        for e in errors:
            print(f"ERROR: {e}")
        sys.exit(2)
    if a.validate_only:
        total = sum(s["duration"] for s in cfg["scenes"])
        print(f"VALID {a.scene}: {len(cfg['scenes'])} scenes, {total:.1f}s, "
              f"{len(warnings)} warning(s)")
        return
    if not a.out:
        ap.error("out.mp4 required unless --validate-only")
    if Image is None:
        print("ERROR: rendering requires Pillow (see requirements.txt); "
              "--validate-only works without it", file=sys.stderr)
        sys.exit(2)
    if not shutil.which("ffmpeg"):
        print("ERROR: rendering requires ffmpeg on PATH; "
              "--validate-only works without it", file=sys.stderr)
        sys.exit(2)

    fmt = cfg["format"]
    W = a.width or fmt["width"]
    H = a.height or fmt["height"]
    FPS = a.fps or fmt["fps"]
    scenes = cfg["scenes"]
    starts, acc = [], 0.0
    for s in scenes:
        starts.append(acc)
        acc += s["duration"]
    total = acc
    n_frames = int(round(total * FPS))

    out_dir = os.path.dirname(os.path.abspath(a.out))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "narration.txt"), "w", encoding="utf-8") as f:
        for s in scenes:
            f.write(f"[{s['id']} {s['duration']}s] {s.get('narration', '')}\n")
    with open(os.path.join(out_dir, "captions.srt"), "w", encoding="utf-8") as f:
        for i, s in enumerate(scenes, 1):
            f.write(f"{i}\n{srt_time(starts[i - 1])} --> "
                    f"{srt_time(starts[i - 1] + s['duration'])}\n{s.get('caption', '')}\n\n")

    audio_inputs, fc, audio_warn, voice_status = build_audio(cfg, cfg_dir, total, starts)
    warnings += audio_warn
    for w in audio_warn:
        print(f"WARN: {w}")

    part = a.out + ".part.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + audio_inputs + [
           "-filter_complex", fc, "-map", "0:v", "-map", "[aout]",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(a.crf),
           "-preset", a.preset, "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
           "-t", f"{total:.3f}", "-movflags", "+faststart", part]
    renderer = Renderer(cfg, W, H)
    t0 = time.time()
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(n_frames):
            p.stdin.write(renderer.frame_at(scenes, starts, i / FPS).tobytes())
        p.stdin.close()
    except BrokenPipeError:
        pass
    err = p.stderr.read().decode(errors="ignore")
    p.wait()
    wall = time.time() - t0
    if p.returncode != 0:
        print(err[-3000:])
        if os.path.exists(part):
            os.remove(part)
        sys.exit(1)
    os.replace(part, a.out)  # atomic: a killed render never leaves a corrupt final
    if renderer.warnings:
        warnings.append(f"caption font shrunk to fit in scenes: {renderer.warnings}")

    sha = hashlib.sha256(open(a.out, "rb").read()).hexdigest()
    report = {
        "scene_file": os.path.abspath(a.scene), "output": os.path.abspath(a.out),
        "title": cfg.get("title", ""), "width": W, "height": H, "fps": FPS,
        "duration_s": total, "frames": n_frames, "scenes": len(scenes),
        "render_wall_s": round(wall, 2),
        "render_fps": round(n_frames / wall, 2) if wall else None,
        "realtime_factor": round(total / wall, 2) if wall else None,
        "output_bytes": os.path.getsize(a.out), "output_sha256": sha,
        "voice_status": voice_status, "warnings": warnings,
        "cost_usd": 0, "cost_note": "local PIL+ffmpeg, no paid service, no installs",
    }
    with open(os.path.join(out_dir, "render-report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"OK {a.out} {W}x{H}@{FPS} {total:.1f}s frames={n_frames} "
          f"wall={wall:.1f}s ({report['realtime_factor']}x realtime) "
          f"voice={voice_status} cost=$0")


if __name__ == "__main__":
    main()
