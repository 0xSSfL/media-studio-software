#!/usr/bin/env python3
"""Editorial slide renderer (Pillow + libraqm RTL shaping), JSON-config driven.

The module imports with the standard library only; Pillow is imported lazily
in slide()/main() so config handling and text wrapping work (and tests pass)
without it. Each slide: {file, kicker, title, lines[], chips[], accent,
footer?, footer_l?}. Canvas size, fonts, direction/language and footers are
config parameters (JSON config file's "design" section and/or per-slide
keys), not hardcoded paths or episode text.

Usage:
  python3 design.py SLIDES.json [--config config.json] [--out-dir DIR]
SLIDES.json: {"slides": [...]} (a bare list also works). Slide "file" paths
are relative to --out-dir (default: current directory).
Stdout: one JSON summary object.
"""
import argparse
import json
import os
import sys

DEFAULTS = {
    "width": 1280,
    "height": 720,
    "direction": "rtl",       # "rtl" or "ltr"
    "language": "ar",         # shaping language passed to Pillow/libraqm
    # Font files: first existing path wins. Override in config for your system.
    "font_title_candidates": [
        "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "font_body_candidates": [
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ],
    "font_bold_candidates": [
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
    "font_ltr_candidates": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ],
    "footer": "",
    "footer_l": "",
}

BG = (13, 17, 23)
PANEL = (22, 28, 38)
INK = (240, 243, 247)
MUT = (160, 170, 185)
ACCENTS = {"green": (46, 204, 113), "amber": (245, 176, 65),
           "red": (231, 76, 60), "blue": (52, 152, 219),
           "purple": (155, 89, 182)}


def resolve_font(candidates, explicit=None):
    """Return the explicit font path, else first existing candidate."""
    if explicit:
        return explicit
    for p in candidates or []:
        if os.path.exists(p):
            return p
    raise FileNotFoundError(
        f"no font found among {candidates!r}; set font paths in config "
        "(design.font_title / font_body / font_bold / font_ltr)")


def wrap(draw, text, font, maxw):
    """Greedy word wrap using draw.textlength (any object with that method)."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def slide(cfg, out, design_cfg=None):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as e:
        raise SystemExit(json.dumps({
            "error": f"Pillow not installed; install requirements.lock.txt ({e})"}))
    c = {**DEFAULTS, **(design_cfg or {})}
    W, H = int(cfg.get("width", c["width"])), int(cfg.get("height", c["height"]))
    direction = cfg.get("direction", c["direction"])
    language = cfg.get("language", c["language"])
    rtl_mode = direction == "rtl"
    f_title = resolve_font(c["font_title_candidates"], c.get("font_title"))
    f_body = resolve_font(c["font_body_candidates"], c.get("font_body"))
    f_bold = resolve_font(c["font_bold_candidates"], c.get("font_bold"))
    f_ltr = resolve_font(c["font_ltr_candidates"], c.get("font_ltr"))

    def font(p, s):
        return ImageFont.truetype(p, s)

    def text(d, xy, s, f, fill):
        anchor = "ra" if rtl_mode else "la"
        d.text(xy, s, font=f, fill=fill, anchor=anchor,
               direction=direction, language=language)

    acc = ACCENTS.get(cfg.get("accent", "green"), ACCENTS["green"])
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # subtle diagonal bands + accent bar (reading-start side)
    for i in range(-4, 10):
        d.line([(i * 180, H), (i * 180 + 360, 0)], fill=(17, 22, 30), width=46)
    if rtl_mode:
        d.rectangle([W - 14, 0, W, H], fill=acc)
    else:
        d.rectangle([0, 0, 14, H], fill=acc)
    d.rounded_rectangle([70, 56, W - 70, H - 150], radius=28, fill=PANEL,
                        outline=(45, 55, 70), width=2)
    x_text = W - 120 if rtl_mode else 120
    y = 96
    if cfg.get("kicker"):
        text(d, (x_text, y), cfg["kicker"], font(f_bold, 30), acc)
        y += 58
    for ln in wrap(d, cfg["title"], font(f_title, 58), W - 260):
        text(d, (x_text, y), ln, font(f_title, 58), INK)
        y += 84
    y += 14
    d.line([(W - 420, y), (W - 120, y)] if rtl_mode else [(120, y), (420, y)],
           fill=acc, width=5)
    y += 34
    for line in cfg.get("lines", []):
        for ln in wrap(d, line, font(f_body, 36), W - 300):
            text(d, (W - 150 if rtl_mode else 150, y), ln, font(f_body, 36), MUT)
            y += 54
        y += 10
    # chips row (first chip at reading-start side)
    x = W - 120 if rtl_mode else 120
    for chip in cfg.get("chips", []):
        f = font(f_bold, 32)
        tw = d.textlength(chip, font=f) + 44
        if rtl_mode:
            d.rounded_rectangle([x - tw, H - 232, x, H - 168], radius=32, fill=acc)
            text(d, (x - 22, H - 222), chip, f, (10, 14, 18))
            x -= tw + 18
        else:
            d.rounded_rectangle([x, H - 232, x + tw, H - 168], radius=32, fill=acc)
            text(d, (x + 22, H - 222), chip, f, (10, 14, 18))
            x += tw + 18
    footer = cfg.get("footer", c["footer"])
    if footer:
        text(d, (W - 70 if rtl_mode else 70, H - 56), footer,
             font(f_body, 24), (110, 120, 135))
    footer_l = cfg.get("footer_l", c["footer_l"])
    if footer_l:
        d.text((70 if rtl_mode else W - 70, H - 56), footer_l,
               font=font(f_ltr, 24), fill=(110, 120, 135),
               anchor="la" if rtl_mode else "ra")
    im.save(out, quality=92)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Render editorial slides from JSON config.")
    ap.add_argument("slides", help='JSON file: {"slides":[{file,title,...}]}')
    ap.add_argument("--config", help="JSON config file; uses its 'design' section")
    ap.add_argument("--out-dir", default=".", help="base dir for slide file paths")
    a = ap.parse_args(argv)
    design_cfg = {}
    if a.config:
        with open(a.config, encoding="utf-8") as fh:
            design_cfg = json.load(fh).get("design", {})
    with open(a.slides, encoding="utf-8") as fh:
        data = json.load(fh)
    slides = data["slides"] if isinstance(data, dict) else data
    os.makedirs(a.out_dir, exist_ok=True)
    written = []
    for s in slides:
        out = os.path.join(a.out_dir, s["file"])
        slide(s, out, design_cfg)
        written.append(out)
    print(json.dumps({"slides": len(written), "files": written},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
