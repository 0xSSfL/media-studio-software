#!/usr/bin/env python3
"""Validation renders for assets-v2: contact sheets + rig rotation/prop proof."""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
M = json.load(open(ROOT / "manifest.json"))
PARTS = {(p["character"], p["part"]): p for p in M["parts"]}
CHARS = ["amin", "souad", "hassan", "taher"]
EXPR = M["expressions"]

def load(char, part):
    return Image.open(ROOT / PARTS[(char, part)]["file"]).convert("RGBA")

def pivot(char, part):
    return PARTS[(char, part)]["pivot_px"]

def label(d, xy, text):
    d.rectangle([xy[0], xy[1], xy[0] + 8 + len(text) * 7, xy[1] + 18], fill=(20, 20, 20))
    d.text((xy[0] + 4, xy[1] + 3), text, fill=(255, 255, 0))

# ---- cast sheet: front / 3q / side ----
sheet = Image.new("RGB", (1600, 1250), (255, 242, 224)); d = ImageDraw.Draw(sheet)
for i, c in enumerate(CHARS):
    for j, v in enumerate(["front", "three-quarter", "side"]):
        im = load(c, f"full-{v}"); im.thumbnail((380, 380))
        x, y = i * 400 + 10, j * 415 + 25
        sheet.paste(im, (x, y), im); label(d, (x, y - 20), f"{c} {v}")
sheet.save(ROOT / "cast-contact-sheet.png", optimize=True)

# ---- expression sheet ----
sheet = Image.new("RGB", (1600, 1020), (255, 242, 224)); d = ImageDraw.Draw(sheet)
for i, c in enumerate(CHARS):
    for j, e in enumerate(EXPR):
        im = load(c, f"head-{e}"); im.thumbnail((380, 155))
        x, y = i * 400 + 10, j * 170 + 22
        sheet.paste(im, (x, y), im); label(d, (x, y - 18), f"{c} {e}")
sheet.save(ROOT / "expression-contact-sheet.png", optimize=True)

# ---- parts sheet on checker ----
names = ["head-cast", "head-base", "torso", "arm-left-upper", "arm-left-lower",
         "hand-left-open", "hand-left-grip", "leg-left-upper", "leg-left-lower", "foot-left"]
sheet = Image.new("RGB", (1600, 1250), (190, 190, 190)); d = ImageDraw.Draw(sheet)
for yy in range(0, 1250, 32):
    for xx in range(0, 1600, 32):
        if (xx // 32 + yy // 32) % 2:
            d.rectangle([xx, yy, xx + 31, yy + 31], fill=(225, 225, 225))
for i, c in enumerate(CHARS):
    acc = [p for (cc, p) in PARTS if cc == c and p.startswith("accessory")][0]
    row = names + [acc, "lids-closed", "mouth-shocked", "eyes-shocked", "brows-angry"]
    for j, n in enumerate(row):
        im = load(c, n); im.thumbnail((185, 72))
        x, y = i * 400 + 8, j * 82 + 20
        sheet.paste(im, (x, y), im); label(d, (x + 195, y), n)
for j, n in enumerate(["bag", "crate"]):
    im = load("props", n); im.thumbnail((300, 110))
    sheet.paste(im, (1250, 1080 + j * 0), im) if j == 0 else sheet.paste(im, (900, 1080), im)
label(d, (1250, 1060), "prop bag"); label(d, (900, 1060), "prop crate")
sheet.save(ROOT / "parts-contact-sheet.png", optimize=True)

# ---- rig assembly with rotations / IK ----
def place(canvas, im, piv, target, angle_deg=0, scale=1.0):
    if scale != 1.0:
        im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        piv = (piv[0] * scale, piv[1] * scale)
    pad = 700
    big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    big.paste(im, (pad, pad), im)
    if angle_deg:
        big = big.rotate(angle_deg, resample=Image.BICUBIC,
                         center=(pad + piv[0], pad + piv[1]))
    canvas.alpha_composite(big, (int(target[0] - piv[0] - pad), int(target[1] - piv[1] - pad)))

def seg_angle(p0, p1, rest0, rest1):
    """rotation (PIL, CCW positive) taking rest direction to target direction"""
    a_rest = math.atan2(rest1[1] - rest0[1], rest1[0] - rest0[0])
    a_tgt = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    return -math.degrees(a_tgt - a_rest)

def ik(shoulder, elbow_rest, wrist_rest, target, bend=1):
    l1 = math.dist(shoulder, elbow_rest); l2 = math.dist(elbow_rest, wrist_rest)
    d = min(math.dist(shoulder, target), l1 + l2 - 2)
    a = math.atan2(target[1] - shoulder[1], target[0] - shoulder[0])
    cos_e = max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
    ea = a + bend * math.acos(cos_e)
    elbow = (shoulder[0] + l1 * math.cos(ea), shoulder[1] + l1 * math.sin(ea))
    wrist = (shoulder[0] + d * math.cos(a), shoulder[1] + d * math.sin(a))
    return elbow, wrist

def assemble(char, pose):
    info = M["characters"][char]["front"]; at = info["attach_front"]
    neck = tuple(info["neck"])
    W, H = 760, 1250
    cv = Image.new("RGBA", (W, H), (255, 242, 224, 255))
    ox = W / 2 - neck[0]; oy = 60
    def T(p): return (p[0] + ox, p[1] + oy)
    # legs
    for side in ["left", "right"]:
        hip, knee, ankle = at[f"hip_{side}"], at[f"knee_{side}"], at[f"ankle_{side}"]
        la = pose.get(f"leg_{side}", 0)
        place(cv, load(char, f"leg-{side}-upper"), pivot(char, f"leg-{side}-upper"), T(hip), la)
        # knee position after upper rotation
        th = math.radians(-la)
        kx = hip[0] + (knee[0] - hip[0]) * math.cos(th) - (knee[1] - hip[1]) * math.sin(th)
        ky = hip[1] + (knee[0] - hip[0]) * math.sin(th) + (knee[1] - hip[1]) * math.cos(th)
        ka = la + pose.get(f"knee_{side}", 0)
        place(cv, load(char, f"leg-{side}-lower"), pivot(char, f"leg-{side}-lower"), T((kx, ky)), ka)
        th2 = math.radians(-ka)
        ax = kx + (ankle[0] - knee[0]) * math.cos(th2) - (ankle[1] - knee[1]) * math.sin(th2)
        ay = ky + (ankle[0] - knee[0]) * math.sin(th2) + (ankle[1] - knee[1]) * math.cos(th2)
        place(cv, load(char, f"foot-{side}"), pivot(char, f"foot-{side}"), T((ax, ay)), ka)
    # far arm, torso, near arm (IK targets in figure coords)
    def arm(side, z_hand_part="open"):
        sh, el, wr = at[f"shoulder_{side}"], at[f"elbow_{side}"], at[f"wrist_{side}"]
        if f"hand_target_{side}" in pose:
            el2, wr2 = ik(sh, el, wr, pose[f"hand_target_{side}"],
                          bend=pose.get(f"bend_{side}", 1))
            a1 = seg_angle(sh, el2, sh, el); a2 = seg_angle(el2, wr2, el, wr)
            place(cv, load(char, f"arm-{side}-upper"), pivot(char, f"arm-{side}-upper"), T(sh), a1)
            place(cv, load(char, f"arm-{side}-lower"), pivot(char, f"arm-{side}-lower"), T(el2), a2)
            return wr2, a2
        a1 = pose.get(f"arm_{side}", 0); a2 = a1 + pose.get(f"elbow_{side}", 0)
        place(cv, load(char, f"arm-{side}-upper"), pivot(char, f"arm-{side}-upper"), T(sh), a1)
        th = math.radians(-a1)
        ex = sh[0] + (el[0] - sh[0]) * math.cos(th) - (el[1] - sh[1]) * math.sin(th)
        ey = sh[1] + (el[0] - sh[0]) * math.sin(th) + (el[1] - sh[1]) * math.cos(th)
        place(cv, load(char, f"arm-{side}-lower"), pivot(char, f"arm-{side}-lower"), T((ex, ey)), a2)
        th2 = math.radians(-a2)
        wx = ex + (wr[0] - el[0]) * math.cos(th2) - (wr[1] - el[1]) * math.sin(th2)
        wy = ey + (wr[0] - el[0]) * math.sin(th2) + (wr[1] - el[1]) * math.cos(th2)
        return (wx, wy), a2
    wl, al = arm("left")
    place(cv, load(char, "torso"), pivot(char, "torso"), T(neck))
    if "prop" in pose:
        prop, ptarget, pscale = pose["prop"]
        place(cv, load("props", prop), pivot("props", prop), T(ptarget), scale=pscale)
    wr_, ar = arm("right")
    # hands
    for side, (wpos, ang) in [("left", (wl, al)), ("right", (wr_, ar))]:
        part = f"hand-{side}-{pose.get(f'hand_{side}', 'open')}"
        place(cv, load(char, part), pivot(char, part), T(wpos), ang)
    # head: cast or layered expression
    if "expr" in pose:
        e = pose["expr"]
        base = load(char, "head-base"); cast = load(char, "head-cast")
        sc = cast.width / base.width
        tilt = pose.get("head_tilt", 0)
        place(cv, base, pivot(char, "head-base"), T(neck), tilt, scale=sc)
        for layer in [f"brows-{e}", f"eyes-{e}", f"mouth-{e}"]:
            if (char, layer) in PARTS:
                # face layers share head-base canvas; pivot is head centre
                place(cv, load(char, layer), pivot(char, layer),
                      T((neck[0] + (pivot(char, layer)[0] - pivot(char, "head-base")[0]) * sc,
                         neck[1] + (pivot(char, layer)[1] - pivot(char, "head-base")[1]) * sc)),
                      tilt, scale=sc)
    else:
        place(cv, load(char, "head-cast"), pivot(char, "head-cast"), T(neck),
              pose.get("head_tilt", 0))
    return cv

panels = []
# Amin waving + shocked layered face
panels.append(("amin wave + shocked face layers",
               assemble("amin", {"arm_right": 138, "elbow_right": -22, "arm_left": 18,
                                 "expr": "shocked", "head_tilt": -6})))
# Souad holding bag in left grip hand (IK), happy face
bag = load("props", "bag"); bsc = 0.44
souad_at = M["characters"]["souad"]["front"]["attach_front"]
bag_top = (souad_at["wrist_left"][0] - 25, souad_at["wrist_left"][1] + 42)
panels.append(("souad bag grip (IK) + happy face",
               assemble("souad", {"hand_target_left": bag_top, "bend_left": -1,
                                  "hand_left": "grip", "expr": "happy",
                                  "prop": ("bag", bag_top, bsc)})))
# Hassan holding crate with both grip hands (IK), angry face
h_at = M["characters"]["hassan"]["front"]["attach_front"]
crate_c = (254, 805); csc = 0.56
crate = load("props", "crate")
gl = (crate_c[0] - crate.width * csc / 2 + 52 * csc, crate_c[1] - crate.height * csc + crate.height * csc * 0.72 - 28)
gr = (crate_c[0] + crate.width * csc / 2 - 52 * csc, gl[1])
panels.append(("hassan crate both grips (IK) + angry face",
               assemble("hassan", {"hand_target_left": gl, "bend_left": -1, "hand_left": "grip",
                                   "hand_target_right": gr, "bend_right": 1, "hand_right": "grip",
                                   "expr": "angry", "prop": ("crate", crate_c, csc)})))
# Taher stride + suspicious face, head tilt
panels.append(("taher stride + suspicious face",
               assemble("taher", {"leg_left": 16, "knee_left": -10, "leg_right": -13,
                                  "arm_left": -22, "arm_right": 22,
                                  "expr": "suspicious", "head_tilt": 7})))
sheet = Image.new("RGB", (1600, 1320), (255, 242, 224)); d = ImageDraw.Draw(sheet)
for i, (title, im) in enumerate(panels):
    im2 = im.convert("RGB"); im2.thumbnail((390, 1280))
    x = i * 400 + 5
    sheet.paste(im2, (x, 30)); label(d, (x, 6), title)
sheet.save(ROOT / "rig-proof.png", optimize=True)
print("validation sheets written")
