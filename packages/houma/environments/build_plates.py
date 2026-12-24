#!/usr/bin/env python3
"""Houma environments: name raw plates, derive morning/evening grades
(geometry-identical colour grades, NOT regenerated), guide overlays,
occlusion masks, contact sheet, manifest. Reproducible, $0.
Raw inputs are the 4 image-model plates in raw/ (see README provenance).
"""
import json, os, shutil
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
FONT=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30)
FONT_S=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',24)

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "raw")
# raw file -> plate id (generation order recorded in README)
PLATES = [
    ("media-generation-edit-the-first-image-into-a-cl-0-5db9a7e3-972e-46cd-a8c6-6acf1b34b4f2.webp",
     "01-street-hanout-wide", "Street + hanout exterior (wide establishing)"),
    ("media-generation-create-a-new-empty-animation-b-0-5f9dc169-a172-47e6-a44e-d1c62cf5b025.webp",
     "02-cafe-corner", "Cafe corner (medium-wide)"),
    ("media-generation-create-a-new-empty-animation-b-0-e7a94cf0-bbab-4852-ac73-0c1bed26f356.webp",
     "03-apartment-entrance", "Apartment entrance / Taher doorway (medium)"),
    ("media-generation-create-a-new-empty-animation-b-0-9ecafad0-509e-40d3-a13c-799b88af7bec.webp",
     "04-bakery-barber", "Bakery + barber (medium-wide)"),
]
# staging data in 1152x2048 plate pixels, read off the actual plates
STAGE = {
 "01-street-hanout-wide": dict(horizon_y=965, threshold_y=1235, mg_ground_y=1500, fg_ground_y=1860,
    char_h_at_threshold=430, char_h_mg=600, char_h_fg=800,
    fg_occluder="utility pole x=25..105 full height + tree canopy top-left; enter/exit behind pole",
    mg="hanout front + fence wall, x=140..820", bg="street receding right, vanishing ~ (1010,965)"),
 "02-cafe-corner": dict(horizon_y=950, threshold_y=1185, mg_ground_y=1500, fg_ground_y=1860,
    char_h_at_threshold=450, char_h_mg=600, char_h_fg=800,
    fg_occluder="tree canopy top-left corner only; chairs/tables at x<260 and x=720..900 are set dressing, stage between them",
    mg="cafe counter/awning x=210..760", bg="street receding right, vanishing ~ (1030,950)"),
 "03-apartment-entrance": dict(horizon_y=1010, threshold_y=1245, mg_ground_y=1550, fg_ground_y=1900,
    char_h_at_threshold=470, char_h_mg=630, char_h_fg=830,
    door_box=[455,655,685,1245],
    fg_occluder="tree + planter at far left x<120; fence/gate left of doorway",
    mg="recessed doorway x=455..685 (door ajar, stairwell), mailboxes/intercom right of door, hanout edge far right",
    bg="balcony/shuttered windows above; no street depth in this angle"),
 "04-bakery-barber": dict(horizon_y=960, threshold_y=1185, mg_ground_y=1500, fg_ground_y=1860,
    char_h_at_threshold=450, char_h_mg=600, char_h_fg=800,
    fg_occluder="utility pole x=55..130 full height + tree canopy top-left",
    mg="bakery window left, barber pole x~835, barber glass right", bg="street receding right, vanishing ~ (1020,960)"),
}

def grade(im, kind):
    """Morning = cooler/brighter; evening = warm/darker, blue shadows.
    Colour only: geometry, shadows and staging lines are identical."""
    im = im.convert("RGB")
    if kind == "morning":
        im = ImageEnhance.Brightness(im).enhance(1.06)
        im = ImageEnhance.Color(im).enhance(0.92)
        r, g, b = im.split()
        r = r.point(lambda v: int(v * 0.96)); b = b.point(lambda v: min(255, int(v * 1.08 + 6)))
        im = Image.merge("RGB", (r, g, b))
    elif kind == "evening":
        im = ImageEnhance.Brightness(im).enhance(0.82)
        im = ImageEnhance.Color(im).enhance(1.12)
        im = ImageEnhance.Contrast(im).enhance(1.05)
        r, g, b = im.split()
        r = r.point(lambda v: min(255, int(v * 1.10 + 8)))
        g = g.point(lambda v: int(v * 0.94))
        b = b.point(lambda v: int(v * 0.78))
        im = Image.merge("RGB", (r, g, b))
        # gentle vignette
        w, h = im.size
        vig = Image.new("L", (w // 4, h // 4), 0)
        d = ImageDraw.Draw(vig)
        d.ellipse((-w // 8, -h // 10, w // 4 + w // 8, h // 4 + h // 10), fill=255)
        vig = vig.resize((w, h)).filter(ImageFilter.GaussianBlur(120))
        im = Image.composite(im, ImageEnhance.Brightness(im).enhance(0.72), vig)
    return im

def guide(im, pid):
    im = im.convert("RGB").copy(); d = ImageDraw.Draw(im, "RGBA")
    s = STAGE[pid]; W, H = im.size
    for y, c, lab in [(s["horizon_y"], (80,180,255), "HORIZON / eye level"),
                      (s["threshold_y"], (255,210,60), "THRESHOLD ground (bg actors)"),
                      (s["mg_ground_y"], (90,255,140), "MG ground (main staging)"),
                      (s["fg_ground_y"], (255,120,200), "FG ground (close / exit)")]:
        d.line([(0, y), (W, y)], fill=c + (255,), width=4)
        d.rectangle([8, y - 44, 20 + 19 * len(lab), y - 4], fill=(0, 0, 0, 180))
        d.text((14, y - 40), lab, fill=c + (255,), font=FONT)
    # caption safe area
    d.rectangle([0, H - 300, W, H], outline=(255, 80, 80, 255), width=5)
    d.rectangle([8, H - 348, 860, H - 304], fill=(0, 0, 0, 180))
    d.text((14, H - 342), "CAPTION SAFE AREA - keep feet above if possible", fill=(255, 120, 120, 255), font=FONT_S)
    # shadow direction arrow (sun upper-right -> shadows lower-left)
    d.line([(W - 90, 300), (W - 300, 520)], fill=(255, 255, 255, 255), width=8)
    d.polygon([(W - 300, 520), (W - 255, 500), (W - 285, 455)], fill=(255, 255, 255, 255))
    d.rectangle([W - 760, 240, W - 40, 284], fill=(0, 0, 0, 180))
    d.text((W - 750, 246), "SUN upper-right, shadows -> lower-left", fill=(255, 255, 255, 255), font=FONT_S)
    if "door_box" in s:
        d.rectangle(s["door_box"], outline=(90, 255, 140, 255), width=6)
        d.rectangle([s["door_box"][0], s["door_box"][1] - 44, s["door_box"][0] + 560, s["door_box"][1] - 4], fill=(0,0,0,180))
        d.text((s["door_box"][0] + 6, s["door_box"][1] - 40), "DOORWAY (queue blocks this)", fill=(90,255,140,255), font=FONT)
    return im

def main():
    for sub in ("plates", "guides", "masks"):
        os.makedirs(os.path.join(BASE, sub), exist_ok=True)
    manifest = {"size": [1152, 2048], "aspect": "9:16", "shadow_direction": "sun upper-right, shadows fall lower-left",
                "plates": []}
    thumbs = []
    for raw, pid, title in PLATES:
        src = Image.open(os.path.join(RAW, raw)).convert("RGB")
        assert src.size == (1152, 2048), (pid, src.size)
        entry = {"id": pid, "title": title, "raw_source": "raw/" + raw, "staging": STAGE[pid], "variants": {}}
        for kind in ("day", "morning", "evening"):
            out = src if kind == "day" else grade(src, kind)
            name = f"plates/{pid}-{kind}.webp"
            out.save(os.path.join(BASE, name), quality=92)
            entry["variants"][kind] = name
            t = out.copy(); t.thumbnail((288, 512)); thumbs.append((f"{pid} {kind}", t))
        guide(src, pid).save(os.path.join(BASE, f"guides/{pid}-guide.jpg"), quality=88)
        entry["guide"] = f"guides/{pid}-guide.jpg"
        manifest["plates"].append(entry)
    # occlusion masks: white = baked foreground occluder (clip entering chars with these)
    masks = {"01-street-hanout-wide": [(25, 0, 105, 2048)], "04-bakery-barber": [(55, 0, 130, 2048)],
             "02-cafe-corner": [], "03-apartment-entrance": [(0, 900, 120, 2048)]}
    for pid, boxes in masks.items():
        m = Image.new("L", (1152, 2048), 0); d = ImageDraw.Draw(m)
        for b in boxes: d.rectangle(b, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(3))
        m.save(os.path.join(BASE, f"masks/{pid}-fg-mask.png"))
    # contact sheet: rows = plates, cols = day/morning/evening
    cw, ch, lab = 288, 512, 26
    sheet = Image.new("RGB", (cw * 3, (ch + lab) * 4), (18, 18, 18)); d = ImageDraw.Draw(sheet)
    for i, (label, t) in enumerate(thumbs):
        x, y = (i % 3) * cw, (i // 3) * (ch + lab)
        d.text((x + 6, y + 4), label, fill=(255, 255, 120), font=FONT_S); sheet.paste(t, (x, y + lab))
    sheet.save(os.path.join(BASE, "contact-sheet.jpg"), quality=88)
    with open(os.path.join(BASE, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print("OK", len(manifest["plates"]), "plates x3 variants, guides, masks, contact-sheet")

if __name__ == "__main__":
    main()
