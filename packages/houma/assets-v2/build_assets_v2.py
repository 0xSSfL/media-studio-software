#!/usr/bin/env python3
"""Houma assets-v2: animation-ready layered raster parts for approved Director cast.
Sources: per-character model sheets generated 2026-12-24 from approved cast/expression
sheets (identity-locked), in source-gen/. Props repaired from houma-anim/assets/props.
No character redesign: parts are keyed/cut from generated sheets; hidden joint
artwork = rounded limb caps + stubs painted in sampled limb colour under torso/head.
"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parent
GEN = ROOT / "source-gen"
OLD_PROPS = ROOT.parent / "legacy-props"  # D18-restored houma-anim props (was ../houma-anim/assets/props)
CREAM = np.array([255., 242., 224.])
EXPR = ["neutral", "happy", "shocked", "angry", "suspicious", "sad"]
CHARS = {
    "amin":   dict(file="media-generation-animation-character-model-shee-0-755d783d-43e5-48a4-bce5-5996e3afc47e.webp",
                   legacy="cap-striped", torso="teal", accessory="cap-red", chin_overlap=55),
    "souad":  dict(file="media-generation-animation-character-model-shee-0-90de8f28-0041-4704-a361-79c820f407f2.webp",
                   legacy="hijab-yellow", torso="yellow", accessory="hijab", chin_overlap=120),
    "hassan": dict(file="media-generation-animation-character-model-shee-0-584f8987-2fe7-44e0-91aa-0890c3309846.webp",
                   legacy="vendor-orange", torso="orange", accessory="cap-navy", chin_overlap=55),
    "taher":  dict(file="media-generation-animation-character-model-shee-0-bc175895-f37f-452d-a910-9be4eb8be271.webp",
                   legacy="glasses-green", torso="green", accessory="glasses", chin_overlap=45),
}
manifest = {"version": "assets-v2", "date": "2026-12-24",
            "cast": {k: v["legacy"] for k, v in CHARS.items()},
            "expressions": EXPR, "parts": [], "characters": {}, "notes": []}

# ---------- colour classes ----------
def classes(rgb):
    r, g, b = [rgb[:, :, i].astype(int) for i in range(3)]
    mx, mn = rgb.max(2).astype(int), rgb.min(2).astype(int)
    return {
        "dark": mx < 115,
        "skin": (r > 195) & (g > 125) & (g < 215) & (b < 165) & (r > g) & (g > b),
        "teal": (g > 115) & (b > 95) & (r < 110),
        "yellow": (r > 205) & (g > 160) & (b < 95),
        "orange": (r > 215) & (g > 85) & (g < 175) & (b < 85),
        "green": (g > 135) & (r < 120) & (b < 140) & (g > r + 40),
        "magenta": (r > 130) & (g < 95) & (b > 65),
        "red": (r > 145) & (g < 95) & (b < 95),
        "navy": (b > r + 12) & (mx < 135),
        "white": mn > 232,
        "creamish": np.sqrt(((rgb.astype(float) - CREAM) ** 2).sum(2)) < 42,
    }

def key_sheet(path):
    rgb = np.array(Image.open(path).convert("RGB"))
    dist = np.sqrt(((rgb.astype(float) - CREAM) ** 2).sum(2))
    fg = dist > 38
    filled = ndimage.binary_fill_holes(fg)
    interior = ndimage.binary_erosion(filled, iterations=3)
    alpha = np.zeros(dist.shape)
    band = filled & ~interior
    alpha[interior] = 255
    alpha[band] = np.clip((dist[band] - 14) / 55, 0.25, 1) * 255
    out = rgb.astype(float).copy()
    m = band & (alpha > 60) & (alpha < 250)
    a = alpha[m] / 255
    for c in range(3):
        out[:, :, c][m] = np.clip((rgb[:, :, c][m] - (1 - a) * CREAM[c]) / a, 0, 255)
    rgba = np.dstack([out, alpha]).astype(np.uint8)
    return rgb, rgba, filled

def components(mask, min_area=2500):
    lab, _ = ndimage.label(mask)
    out = []
    for i, s in enumerate(ndimage.find_objects(lab), 1):
        m = lab[s] == i
        if m.sum() > min_area:
            out.append((s[0].start, s[1].start, s))
    return sorted(out)  # by y then x

def crop_rgba(rgba, sl, pad=6):
    y0 = max(sl[0].start - pad, 0); y1 = min(sl[0].stop + pad, rgba.shape[0])
    x0 = max(sl[1].start - pad, 0); x1 = min(sl[1].stop + pad, rgba.shape[1])
    return rgba[y0:y1, x0:x1].copy(), (x0, y0)

def save(img_rgba, char, name, pivot, meaning, z=None, extra=None):
    d = ROOT / char; d.mkdir(parents=True, exist_ok=True)
    p = d / f"{name}.png"
    Image.fromarray(img_rgba.astype(np.uint8), "RGBA").save(p, optimize=True)
    e = {"character": char, "part": name, "file": f"{char}/{name}.png",
         "size_px": [int(img_rgba.shape[1]), int(img_rgba.shape[0])],
         "pivot_px": [round(float(pivot[0]), 1), round(float(pivot[1]), 1)],
         "pivot_norm": [round(float(pivot[0] / img_rgba.shape[1]), 4),
                        round(float(pivot[1] / img_rgba.shape[0]), 4)],
         "pivot_meaning": meaning}
    if z is not None: e["z_order"] = z
    if extra: e.update(extra)
    manifest["parts"].append(e)
    return e

def masked(rgba, mask):
    out = rgba.copy(); out[~mask, 3] = 0; return out

def trim(rgba, pad=4):
    ys, xs = np.nonzero(rgba[:, :, 3] > 8)
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad + 1, rgba.shape[0])
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad + 1, rgba.shape[1])
    return rgba[y0:y1, x0:x1].copy(), (x0, y0)

def inpaint(rgba, known):
    """Fill unknown pixels with nearest known colour (alpha 255)."""
    _, idx = ndimage.distance_transform_edt(~known, return_indices=True)
    out = rgba.copy()
    out[~known] = rgba[idx[0][~known], idx[1][~known]]
    out[~known, 3] = 255
    return out

def ellipse_mask(shape, cx, cy, rx, ry):
    yy, xx = np.ogrid[:shape[0], :shape[1]]
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0

def paint_disc(rgba, cx, cy, r, colour):
    im = Image.fromarray(rgba); d = ImageDraw.Draw(im)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(colour) + (255,))
    return np.array(im)

def paint_line(rgba, p0, p1, width, colour):
    im = Image.fromarray(rgba); d = ImageDraw.Draw(im)
    d.line([p0, p1], fill=tuple(colour) + (255,), width=int(width))
    d.ellipse([p1[0] - width/2, p1[1] - width/2, p1[0] + width/2, p1[1] + width/2],
              fill=tuple(colour) + (255,))
    return np.array(im)

def limb_colour(rgba, mask):
    px = rgba[mask & (rgba[:, :, 3] > 200)][:, :3]
    return tuple(int(np.median(px[:, i])) for i in range(3))

# ---------- front-figure segmentation ----------
def segment_front(char, cfg, rgb, rgba, fg):
    cls = classes(rgb)
    torso_col = cls[cfg["torso"]]
    if cfg["torso"] == "teal":
        torso_col = torso_col | (cls["creamish"] & ndimage.binary_dilation(cls["teal"], iterations=45))
    rows = np.nonzero(torso_col.sum(1) > 70)[0]
    torso_top, torso_bot = rows.min(), rows.max()
    head_rows = fg[:torso_top + 10]
    widths = head_rows.sum(1); hy = int(np.argmax(widths))
    xs = np.nonzero(head_rows[hy])[0]
    head_cx, head_rx = (xs.min() + xs.max()) / 2, (xs.max() - xs.min()) / 2
    top = np.nonzero(fg.any(1))[0].min()
    chin = torso_top + cfg["chin_overlap"]
    head_cy, head_ry = (top + chin) / 2, (chin - top) / 2
    head_ell = ellipse_mask(fg.shape, head_cx, head_cy, head_rx * 1.03, head_ry * 1.03)
    neck = (head_cx, chin - 18)

    # torso silhouette: colour mask filled/closed + top arc extended behind head
    tm = ndimage.binary_closing(torso_col, iterations=6)
    tm = ndimage.binary_fill_holes(tm)
    lab, _ = ndimage.label(tm)
    sizes = ndimage.sum(tm, lab, range(1, lab.max() + 1))
    tm = lab == (np.argmax(sizes) + 1)
    tys, txs = np.nonzero(tm)
    tcx, trx = (txs.min() + txs.max()) / 2, (txs.max() - txs.min()) / 2
    tcy, try_ = (torso_top - 75 + torso_bot) / 2, (torso_bot - torso_top + 75) / 2
    torso_ell = ellipse_mask(fg.shape, tcx, tcy, trx * 1.01, try_)
    torso_mask = tm | (torso_ell & (np.arange(fg.shape[0])[:, None] < torso_top + 40))
    torso_mask = ndimage.binary_fill_holes(torso_mask)
    torso_img = inpaint(rgba, tm & (rgba[:, :, 3] > 200) & ~cls["dark"])
    torso_img = masked(torso_img, torso_mask)
    # outline on reconstructed top arc
    edge = torso_mask & ~ndimage.binary_erosion(torso_mask, iterations=4)
    new_edge = edge & (np.arange(fg.shape[0])[:, None] < torso_top + 25)
    torso_img[new_edge] = [62, 36, 24, 255]
    t_trim, t_off = trim(torso_img)
    save(t_trim, char, "torso", (neck[0] - t_off[0], neck[1] - t_off[1]),
         "neck point; closed silhouette, top arc reconstructed behind head", z=30)

    # head (cast expression) + body-less-head
    head_mask = fg & ((np.arange(fg.shape[0])[:, None] < torso_top + 22) | head_ell)
    head_mask &= ~torso_mask | head_ell
    head_img = masked(rgba, head_mask)
    h_trim, h_off = trim(head_img)
    save(h_trim, char, "head-cast", (neck[0] - h_off[0], neck[1] - h_off[1]),
         "neck/chin pivot", z=50)

    # limbs: dark pixels outside torso/head ellipses, below neck line
    limb_zone = cls["dark"] & ~ndimage.binary_dilation(torso_mask, iterations=18) \
        & ~ndimage.binary_dilation(head_ell, iterations=10)
    limb_zone[:int(torso_top) - 5] = False
    lab, _ = ndimage.label(limb_zone)
    comps = []
    for i, s in enumerate(ndimage.find_objects(lab), 1):
        m = lab[s] == i
        if m.sum() > 350:
            ys, xs2 = np.nonzero(lab == i)
            comps.append(dict(mask=(lab == i), cx=xs2.mean(), cy=ys.mean(),
                              x0=xs2.min(), x1=xs2.max(), y0=ys.min(), y1=ys.max(), area=len(xs2)))
    arms = sorted([c for c in comps if c["y0"] < torso_bot - 60], key=lambda c: c["cx"])
    legs = sorted([c for c in comps if c["y0"] >= torso_bot - 60], key=lambda c: c["cx"])
    info = {"neck": neck, "head_cx": head_cx, "torso_top": int(torso_top),
            "torso_bot": int(torso_bot), "tcx": tcx, "trx": trx,
            "ground_y": int(np.nonzero(fg.any(1))[0].max())}
    attach = {}
    for side, comp in zip(["left", "right"], arms[:2]):
        attach.update(split_arm(char, side, comp, rgba, torso_mask, tcx))
    for side, comp in zip(["left", "right"], legs[:2]):
        attach.update(split_leg(char, side, comp, rgba, torso_bot))
    info["attach_front"] = attach
    info["arms_found"] = len(arms); info["legs_found"] = len(legs)
    return info

def row_centre(mask, y):
    xs = np.nonzero(mask[y])[0]
    return (xs.min() + xs.max()) / 2 if len(xs) else None

def split_arm(char, side, comp, rgba, torso_mask, tcx):
    m = comp["mask"]; col = limb_colour(rgba, m)
    ys = np.nonzero(m.any(1))[0]; y0, y1 = ys.min(), ys.max()
    # hand = wide blob at bottom; wrist = last narrow row above it
    widths = {y: np.nonzero(m[y])[0].ptp() + 1 for y in ys}
    wrist = y1 - 55
    for y in range(y1 - 20, y0 + 60, -1):
        if widths.get(y, 99) <= 22:
            wrist = y; break
    elbow = int(y0 + (wrist - y0) * 0.52)
    shoulder = (row_centre(m, y0 + 6) or comp["cx"], y0 + 6)
    elbow_pt = (row_centre(m, elbow) or comp["cx"], elbow)
    wrist_pt = (row_centre(m, wrist) or comp["cx"], wrist)
    halfw = 11
    # upper arm + stub into torso (hidden joint artwork)
    upper = masked(rgba, m & (np.arange(m.shape[0])[:, None] <= elbow + 4))
    stub_end = (tcx + (shoulder[0] - tcx) * 0.35, shoulder[1] + 55)
    upper = paint_line(upper, shoulder, stub_end, halfw * 1.55, col)
    upper = paint_disc(upper, elbow_pt[0], elbow_pt[1], halfw + 3, col)
    u, off = trim(upper)
    save(u, char, f"arm-{side}-upper", (shoulder[0] - off[0], shoulder[1] - off[1]),
         "shoulder pivot; stub extends under torso, rounded elbow cap", z=20 if side == "left" else 40)
    lower = masked(rgba, m & (np.arange(m.shape[0])[:, None] > elbow - 4) &
                   (np.arange(m.shape[0])[:, None] <= wrist + 4))
    lower = paint_disc(lower, elbow_pt[0], elbow_pt[1], halfw + 3, col)
    lower = paint_disc(lower, wrist_pt[0], wrist_pt[1], halfw + 2, col)
    lw, off = trim(lower)
    save(lw, char, f"arm-{side}-lower", (elbow_pt[0] - off[0], elbow_pt[1] - off[1]),
         "elbow pivot; rounded caps both ends", z=20 if side == "left" else 40)
    hand = masked(rgba, m & (np.arange(m.shape[0])[:, None] > wrist - 6))
    hand = paint_disc(hand, wrist_pt[0], wrist_pt[1], halfw + 2, col)
    hd, off = trim(hand)
    save(hd, char, f"hand-{side}-open", (wrist_pt[0] - off[0], wrist_pt[1] - off[1]),
         "wrist pivot; free oval hand", z=45)
    # grip hand: slot cut for handle + finger arcs
    grip = hd.copy()
    gim = Image.fromarray(grip); gd = ImageDraw.Draw(gim)
    cxh, cyh = grip.shape[1] / 2, grip.shape[0] * 0.52
    gd.rectangle([2, cyh - 7, grip.shape[1] - 2, cyh + 7], fill=(0, 0, 0, 0))
    for i in (-1, 0, 1):
        gd.arc([cxh - 16, cyh + 2 + i * 3, cxh + 16, cyh + 30 + i * 3], 15, 165,
               fill=tuple(col) + (255,), width=5)
    grip = np.array(gim)
    save(grip, char, f"hand-{side}-grip", (wrist_pt[0] - off[0], wrist_pt[1] - off[1]),
         "wrist pivot; slot at grip point for bag handle/crate edge", z=60,
         extra={"grip_point_px": [round(float(cxh), 1), round(float(cyh), 1)]})
    fist = np.array(Image.fromarray(hd).resize((int(hd.shape[1] * .88), int(hd.shape[0] * .88)),
                                               Image.LANCZOS))
    save(fist, char, f"hand-{side}-fist", (fist.shape[1] / 2, 8), "wrist pivot (approx)", z=45)
    return {f"shoulder_{side}": [round(float(shoulder[0]), 1), int(shoulder[1])],
            f"elbow_{side}": [round(float(elbow_pt[0]), 1), int(elbow)],
            f"wrist_{side}": [round(float(wrist_pt[0]), 1), int(wrist)]}

def split_leg(char, side, comp, rgba, torso_bot):
    m = comp["mask"]; col = limb_colour(rgba, m)
    ys = np.nonzero(m.any(1))[0]; y0, y1 = ys.min(), ys.max()
    ankle = y1 - 28
    for y in range(y1 - 8, y0 + 40, -1):
        xs = np.nonzero(m[y])[0]
        if len(xs) and xs.ptp() + 1 <= 24:
            ankle = y; break
    knee = int(y0 + (ankle - y0) * 0.5)
    hip = (row_centre(m, y0 + 6) or comp["cx"], y0 + 6)
    knee_pt = (row_centre(m, knee) or comp["cx"], knee)
    ankle_pt = (row_centre(m, ankle) or comp["cx"], ankle)
    halfw = 10
    upper = masked(rgba, m & (np.arange(m.shape[0])[:, None] <= knee + 4))
    upper = paint_line(upper, hip, (hip[0], hip[1] - 80), halfw * 2, col)  # hip stub under torso
    upper = paint_disc(upper, knee_pt[0], knee_pt[1], halfw + 3, col)
    u, off = trim(upper)
    save(u, char, f"leg-{side}-upper", (hip[0] - off[0], hip[1] - off[1]),
         "hip pivot; stub extends under torso, rounded knee cap", z=10)
    lower = masked(rgba, m & (np.arange(m.shape[0])[:, None] > knee - 4) &
                   (np.arange(m.shape[0])[:, None] <= ankle + 4))
    lower = paint_disc(lower, knee_pt[0], knee_pt[1], halfw + 3, col)
    lower = paint_disc(lower, ankle_pt[0], ankle_pt[1], halfw + 2, col)
    lw, off = trim(lower)
    save(lw, char, f"leg-{side}-lower", (knee_pt[0] - off[0], knee_pt[1] - off[1]),
         "knee pivot; rounded caps both ends", z=10)
    foot = masked(rgba, m & (np.arange(m.shape[0])[:, None] > ankle - 6))
    foot = paint_disc(foot, ankle_pt[0], ankle_pt[1], halfw + 2, col)
    ft, off = trim(foot)
    save(ft, char, f"foot-{side}", (ankle_pt[0] - off[0], ankle_pt[1] - off[1]),
         "ankle pivot", z=12)
    return {f"hip_{side}": [round(float(hip[0]), 1), int(hip[1])],
            f"knee_{side}": [round(float(knee_pt[0]), 1), int(knee)],
            f"ankle_{side}": [round(float(ankle_pt[0]), 1), int(ankle)]}

# ---------- expression heads / face layers ----------
def face_layers(char, cfg, rgb, rgba, fg):
    cls = classes(rgb)
    ys, xs = np.nonzero(fg)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    rx, ry = (xs.max() - xs.min()) / 2, (ys.max() - ys.min()) / 2
    sx, sy = (0.72, 0.80) if cfg["accessory"] == "hijab" else (0.90, 0.88)
    interior = ellipse_mask(fg.shape, cx, cy + ry * 0.06, rx * sx, ry * sy)
    acc_col = {"cap-red": cls["red"], "cap-navy": cls["navy"],
               "hijab": cls["magenta"], "glasses": np.zeros(fg.shape, bool)}[cfg["accessory"]]
    if cfg["accessory"].startswith("cap"):  # cap colour only in top region (Amin red cap vs red mouth)
        acc_col = acc_col & (np.arange(fg.shape[0])[:, None] < fg.shape[0] * 0.48)
    feature = (cls["dark"] | cls["white"] | cls["red"]) & interior & ~acc_col
    feature &= fg
    lab, _ = ndimage.label(feature)
    groups = {"brows": np.zeros(fg.shape, bool), "eyes": np.zeros(fg.shape, bool),
              "mouth": np.zeros(fg.shape, bool)}
    for i, s in enumerate(ndimage.find_objects(lab), 1):
        m = lab[s] == i
        if m.sum() < 12:
            continue
        yy, xx = np.nonzero(lab == i)
        hh = ys.max() - ys.min()
        yn = (yy.mean() - ys.min()) / hh
        bt, mt = {"hijab": (0.44, 0.56), "glasses": (0.30, 0.63)}.get(
            cfg["accessory"], (0.40, 0.60))
        if (yy.max() - yy.min()) > 0.22 * hh:
            yn_px = (yy - ys.min()) / hh
            groups["brows"][yy[yn_px < bt], xx[yn_px < bt]] = True
            mid = (yn_px >= bt) & (yn_px < mt)
            groups["eyes"][yy[mid], xx[mid]] = True
            groups["mouth"][yy[yn_px >= mt], xx[yn_px >= mt]] = True
            continue
        g = "brows" if yn < bt else ("mouth" if yn > mt else "eyes")
        groups[g] |= lab == i
    return groups, (cx, cy), acc_col, cls

def process_char(char, cfg):
    rgb, rgba, fg = key_sheet(GEN / cfg["file"])
    comps = components(fg)
    assert len(comps) == 9, (char, len(comps))
    # sort into grid rows: top row 3 bodies, then 2 rows of 3 heads
    comps = sorted(comps, key=lambda c: (round(c[0] / 600), c[1]))
    views = ["front", "three-quarter", "side"]
    infos = {}
    for idx, (y, x, sl) in enumerate(comps):
        crop, off = crop_rgba(rgba, sl)
        crgb = rgb[off[1]:off[1] + crop.shape[0], off[0]:off[0] + crop.shape[1]]
        cfg_mask = crop[:, :, 3] > 8
        # keep only largest component (drop stray fragments)
        lab, _ = ndimage.label(cfg_mask)
        if lab.max() > 1:
            sizes = ndimage.sum(cfg_mask, lab, range(1, lab.max() + 1))
            crop = masked(crop, lab == (np.argmax(sizes) + 1))
            cfg_mask = crop[:, :, 3] > 8
        if idx < 3:
            view = views[idx]
            ground = (crop.shape[1] / 2, crop.shape[0] - 6)
            save(crop, char, f"full-{view}", ground, "ground point between feet")
            if view == "front":
                infos["front"] = segment_front(char, cfg, crgb, crop, cfg_mask)
            else:
                # head/body split for 3q + side
                cls = classes(crgb)
                rows = np.nonzero(cls[cfg["torso"]].sum(1) > 60)[0]
                tt = rows.min() if len(rows) else crop.shape[0] // 2
                chin = tt + cfg["chin_overlap"]
                hm = cfg_mask & (np.arange(crop.shape[0])[:, None] < chin)
                hd, hoff = trim(masked(crop, hm))
                save(hd, char, f"head-{view}", (hd.shape[1] / 2, hd.shape[0] - 20),
                     "neck/chin pivot (approx)", z=50)
                bd, boff = trim(masked(crop, cfg_mask & (np.arange(crop.shape[0])[:, None] >= tt - 10)))
                save(bd, char, f"body-{view}", (bd.shape[1] / 2, 30), "neck point (approx)", z=30)
        else:
            expr = EXPR[idx - 3]
            save(crop, char, f"head-{expr}", (crop.shape[1] / 2, crop.shape[0] - 24),
                 "neck/chin pivot", z=50)
            groups, centre, acc_col, cls = face_layers(char, cfg, crgb, crop, cfg_mask)
            for gname, gm in groups.items():
                if gm.sum() > 30:
                    save(masked(crop, ndimage.binary_dilation(gm, iterations=1)), char,
                         f"{gname}-{expr}", centre,
                         "head-centre pivot; full head-size canvas, overlays head-base", z=55)
            if expr == "neutral":
                feat = groups["brows"] | groups["eyes"] | groups["mouth"]
                edge_band = cfg_mask & ~ndimage.binary_erosion(cfg_mask, iterations=7)
                known = (cls["skin"] | acc_col | edge_band) & cfg_mask & \
                    ~ndimage.binary_dilation(feat, iterations=6)
                base = inpaint(crop, known)
                base = masked(base, cfg_mask)
                # restore accessory pixels exactly
                base[acc_col & cfg_mask] = crop[acc_col & cfg_mask]
                save(base, char, "head-base", (crop.shape[1] / 2, crop.shape[0] - 24),
                     "neck/chin pivot; blank face for brows/eyes/mouth layers", z=50)
                if cfg["accessory"] == "glasses":
                    acc = ndimage.binary_dilation(groups["eyes"] | groups["brows"], iterations=1)
                    save(masked(crop, acc), char, "accessory-glasses", centre,
                         "head-centre pivot; glasses+brows (inseparable line art)", z=56)
                else:
                    acc = ndimage.binary_dilation(acc_col & cfg_mask, iterations=2) & cfg_mask
                    # keep outline adjacent to accessory
                    acc |= cls["dark"] & ndimage.binary_dilation(acc_col, iterations=5) & \
                        (np.arange(crop.shape[0])[:, None] < crop.shape[0] * 0.55)
                    save(masked(crop, acc), char, f"accessory-{cfg['accessory']}", centre,
                         "head-centre pivot; full head-size canvas", z=56)
                    noacc = inpaint(crop, (cls["skin"] | feat) & cfg_mask)
                    noacc = masked(noacc, cfg_mask & ~acc_col)
                    save(noacc, char, "head-no-accessory", (crop.shape[1] / 2, crop.shape[0] - 24),
                         "neck/chin pivot; face+features, accessory removed", z=50)
            if expr == "shocked":
                # eyelids: white eye shapes refilled with skin, outline kept
                skin_px = crop[cls["skin"] & cfg_mask][:, :3]
                skin_col = tuple(int(np.median(skin_px[:, i])) for i in range(3))
                eye_fill = ndimage.binary_fill_holes(
                    ndimage.binary_closing(groups["eyes"], iterations=3))
                lids = np.zeros_like(crop)
                lids[eye_fill] = skin_col + (255,)
                edge = eye_fill & ~ndimage.binary_erosion(eye_fill, iterations=3)
                lids[edge] = (62, 36, 24, 255)
                save(lids, char, "lids-closed", centre,
                     "head-centre pivot; skin lids over shocked-eye shape for blink", z=57)
            if expr == "happy":
                save(masked(crop, ndimage.binary_dilation(groups["eyes"], iterations=1)), char,
                     "eyes-closed-arcs", centre, "head-centre pivot; happy closed-eye arcs", z=57)
    manifest["characters"][char] = {
        "legacy_id": cfg["legacy"], "source_sheet": f"source-gen/{cfg['file']}",
        "front": {k: (v if not isinstance(v, tuple) else list(v)) for k, v in infos["front"].items()},
    }

# ---------- props repair ----------
def repair_props():
    out = ROOT / "props"; out.mkdir(exist_ok=True)
    # bag: drop arm fragment + handle stubs, redraw handle arc
    bag = Image.open(OLD_PROPS / "bag.png").convert("RGBA")
    arr = np.array(bag); m = arr[:, :, 3] > 8
    lab, _ = ndimage.label(m)
    sizes = ndimage.sum(m, lab, range(1, lab.max() + 1))
    keep = lab == (np.argmax(sizes) + 1)
    # remove handle stubs above bag top edge (keep body below y=28 in orig coords)
    keep[:26, :] = False
    arr[~keep, 3] = 0
    bag = Image.fromarray(arr)
    scale = 4
    bag = bag.resize((bag.width * scale, bag.height * scale), Image.LANCZOS)
    canvas = Image.new("RGBA", (bag.width, bag.height + 190), (0, 0, 0, 0))
    canvas.paste(bag, (0, 190), bag)
    d = ImageDraw.Draw(canvas)
    # handle: arc between two top attachment points (approx from silhouette)
    a = np.array(canvas)[:, :, 3] > 8
    ys, xs = np.nonzero(a)
    top_y = ys.min()
    row = np.nonzero(a[top_y + 30])[0]
    x0, x1 = row.min() + 55, row.max() - 55
    d.arc([x0, 18, x1, top_y + 150], 180, 360, fill=(62, 36, 24, 255), width=17)
    canvas.save(out / "bag.png")
    manifest["parts"].append({"character": "props", "part": "bag", "file": "props/bag.png",
        "size_px": list(canvas.size), "pivot_px": [(x0 + x1) / 2, 26],
        "pivot_norm": [round((x0 + x1) / 2 / canvas.width, 4), round(26 / canvas.height, 4)],
        "pivot_meaning": "top centre of handle (grip point)", "z_order": 44,
        "notes": "arm fragment + handle stubs removed; handle arc redrawn in outline colour; 4x upscale of approved prop"})
    # crate: remove torso-orange fragments, fill slat gaps dark, clone-stamp hand bite
    crate = Image.open(OLD_PROPS / "crate.png").convert("RGBA")
    arr = np.array(crate).astype(int)
    r, g, b, al = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    orange = (r > 215) & (g > 85) & (g < 175) & (b < 85) & (al > 8)
    arr[orange] = [70, 44, 26, 255]  # shadow inside slat gaps / behind fruit
    # fruit area top: orange fruit is legit above crate rim (y<55) - restore original there
    orig = np.array(crate).astype(int)
    arr[:55] = orig[:55]
    arr[:55][orange[:55] & (np.arange(arr.shape[1])[None, :] < 45)] = [0, 0, 0, 0]
    # hand bite: transparent notch bottom area -> mirror-clone right plank region
    hole = (arr[:, :, 3] <= 8)
    yy, xx = np.nonzero(hole & (np.arange(arr.shape[0])[:, None] > 78))
    arr[62:][orange[62:]] = [96, 58, 30, 255]
    for y, x in zip(yy, xx):
        sy = y - 40
        if sy > 60 and arr[sy, x, 3] > 8:
            arr[y, x] = arr[sy, x]
    crate = Image.fromarray(arr.astype(np.uint8))
    crate = crate.resize((crate.width * 4, crate.height * 4), Image.LANCZOS)
    # bottom outline
    d = ImageDraw.Draw(crate)
    a = np.array(crate)[:, :, 3] > 8
    ys, xs = np.nonzero(a)
    d.line([(xs.min() + 6, ys.max() - 4), (xs.max() - 6, ys.max() - 4)],
           fill=(62, 36, 24, 255), width=10)
    crate.save(out / "crate.png")
    manifest["parts"].append({"character": "props", "part": "crate", "file": "props/crate.png",
        "size_px": list(crate.size), "pivot_px": [crate.width / 2, crate.height - 8],
        "pivot_norm": [0.5, round((crate.height - 8) / crate.height, 4)],
        "pivot_meaning": "bottom centre; grip points at left/right rim in attach_points",
        "z_order": 44,
        "attach_points": {"grip_left": [26, int(crate.height * 0.72)],
                          "grip_right": [crate.width - 26, int(crate.height * 0.72)]},
        "notes": "torso-orange fragments removed, slat gaps shadow-filled, hand bite mirror clone-stamped; 4x upscale of approved prop"})

if __name__ == "__main__":
    for char, cfg in CHARS.items():
        print("processing", char)
        process_char(char, cfg)
    repair_props()
    manifest["notes"] = [
        "Identity: model sheets generated from approved Director cast+expressions; no redesign. Front arms free, Hassan crate removed, Souad bag removed.",
        "Expression heads ~480-520px wide (was ~180px): ~2.7x resolution.",
        "Limb cut edges: rounded caps at elbow/knee/wrist/ankle + shoulder/hip stubs painted under torso; rotate around pivots, stubs stay hidden behind torso (z-order in manifest).",
        "Face layers (brows/eyes/mouth/lids/accessory) are full head-size canvases with head-centre pivot: stack on head-base at same position/scale.",
        "Mouth set = mouth-neutral/happy/shocked/angry/suspicious/sad (closed/smile/open-O/frown/smirk/sad) for lip-sync swaps; Hassan moustache travels with mouth layer.",
        "Side profiles: face features minimal in source generation (dot eye); use for walk/profile silhouettes, front/3q for dialogue.",
        "Taher accessory-glasses includes brows (inseparable line art); his brows-* layers still provided per expression.",
        "Props are repaired/upscaled from approved v1 props, lower native detail than characters; bag handle redrawn.",
        "Z-order guide: legs 10, far arm 20, torso 30, near arm 40, props 44, hands 45, head 50, face 55-57, grip hands 60.",
    ]
    (ROOT / "manifest.json").write_text(json.dumps(manifest, indent=1, default=lambda o: int(o) if hasattr(o,"item") else str(o)))
    print("parts:", len(manifest["parts"]))
