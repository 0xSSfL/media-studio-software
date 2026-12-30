#!/usr/bin/env python3
"""Houma miniature 'The Leak' — fresh-agent creative independence test.

Original situation (not barber queue / cart / oranges): a ceiling drip falls
into Amin's tea. He proudly opens an umbrella indoors; runoff drips on heads,
Hassan foot-slides a basin chasing the runoff, Souad calmly pushes a plant
under the drip, Amin closes the umbrella and finally drinks in peace.
Silent, publishable=False, no captions. Reuses dot/ performance rig,
character_faces, cinema2, props2, shot_contract; cafe plates from HOUMA_ASSETS.
H 960x540 and V 540x960 are independently blocked (different layouts/plates).
"""
import json, math, os, subprocess as sp, sys, time
from pathlib import Path

FPS = 24
HERE = Path(__file__).resolve().parent
OUT = HERE.parent
PKG = Path.home() / "workspace/projects/software-foundation/media-studio-software/packages/houma"
sys.path.insert(0, str(PKG / "dot"))
os.environ.setdefault("HOUMA_ASSETS", str(Path.home() /
    "workspace/projects/unified-operations/media-studio-dot-integration-2026-12-25"
    "/archive-completion/restored/Houma/02-Light-Tea/source/editable-project"))

import config  # noqa: E402
import performance as P  # noqa: E402
from character_faces import mount  # noqa: E402
mount(P)
import cinema2, props2  # noqa: E402
from performance import Pose  # noqa: E402
from shot_contract import Shot, Sequence, choice, validate_focus  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

SEQ = Sequence([
    Shot("wide_drip_in_tea", 96, "viewer sees drip repeatedly splash into Amin's tea; he is annoyed", "glass+drip"),
    Shot("ceiling_source", 48, "viewer learns the leak comes from a ceiling crack", "crack+drip"),
    Shot("umbrella_opens", 96, "Amin proudly opens umbrella indoors over the tea", "umbrella canopy"),
    Shot("runoff_chase", 144, "runoff drips on heads; Hassan foot-slides basin chasing it, fails", "basin+edges"),
    Shot("plant_solution", 96, "Souad pushes plant under drip; Amin closes umbrella", "plant"),
    Shot("payoff_drink", 96, "drip waters plant; Amin finally drinks his tea in peace", "plant+glass"),
], {"first_splash": 18, "umbrella_open": 190, "runoff_right_head": 258,
    "basin_catch_right": 292, "runoff_left_head": 322, "plant_in_place": 452,
    "umbrella_closed": 478, "first_drink": 520})
N = SEQ.frames  # 576 = 24s

def cl(x, a=0., b=1.): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def seg(f, a, b): return cl((f - a) / (b - a))
def smooth(t): t = cl(t); return t * t * (3 - 2 * t)
def ease_out(t): t = cl(t); return 1 - (1 - t) ** 3
def back(t): t = cl(t); return 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2

# ---- layouts: independently blocked per format/shot -------------------------
# actor: (x, ground, h); table/glass/drip/umbrella/plant/basin in screen px
LAY = {
 "H": {"size": (960, 540),
  "wide": dict(plate="cafe_wide.png", souad=(150, 485, 320), amin=(500, 490, 350),
               hassan=(790, 488, 330), table=(600, 492, 240), glass_x=600,
               umb=(600, 300, 330), plant=(255, 512, 120), basin=(880, 502, 145), drip_top=24),
  "med":  dict(plate="cafe_medium.png", souad=(110, 495, 340), amin=(475, 505, 390),
               hassan=(775, 500, 370), table=(565, 508, 270), glass_x=565,
               umb=(565, 312, 360), plant=(255, 522, 120), basin=(880, 512, 150), drip_top=20),
  "up":   dict(plate="cafe_up.png", crack=(500, 150))},
 "V": {"size": (540, 960),
  "wide": dict(plate="cafe_portrait.png", souad=(95, 790, 340), amin=(255, 830, 390),
               hassan=(435, 865, 360), table=(330, 845, 220), glass_x=330,
               umb=(330, 652, 360), plant=(70, 925, 120), basin=(462, 905, 125), drip_top=110),
  "med":  dict(plate="cafe_portrait.png", crop=(270, 120, 810, 1080),
               souad=(100, 820, 360), amin=(215, 870, 430), hassan=(410, 895, 400),
               table=(295, 880, 240), glass_x=295, umb=(295, 668, 370),
               plant=(70, 940, 125), basin=(475, 925, 135), drip_top=90),
  "up":   dict(plate="cafe_portrait_up.png", crack=(285, 330))},
}
SHOT_LAYOUT = ["wide", "up", "med", "med", "wide", "wide"]
K = float(os.environ.get("HOUMA_SCALE", "1"))  # 2 = native masters
if K != 1:
    def _scale(o, key=""):
        if key == "crop": return o
        if isinstance(o, dict): return {k: _scale(v, k) for k, v in o.items()}
        if isinstance(o, tuple): return tuple(round(v * K) for v in o)
        if isinstance(o, (int, float)): return o * K
        return o
    LAY = _scale(LAY)

_cinema = {}
def cinema(fmt, layout_name):
    key = (fmt, layout_name)
    if key not in _cinema:
        L = LAY[fmt][layout_name]
        plate = Image.open(config.plate_path(L["plate"])).convert("RGB")
        if "crop" in L: plate = plate.crop(L["crop"])
        plate = plate.resize(LAY[fmt]["size"], Image.Resampling.LANCZOS)
        _cinema[key] = cinema2.CinemaFrame(plate, preset="cafe", light=(-.7, -1),
                                           lamps=[(.5, .18, .35, .5)])
    return _cinema[key]

# ---- actor tile helper (screen-space pose targets) --------------------------
TW, TH, TCX, TG, THREF = 560, 520, 280, 460, 400
GRIP_ERR = []
def actor(frame, cine, name, x, ground, h, pose, flip=False, audit=()):
    sc = h / THREF
    def conv(d): return {k: (TCX + (v[0] - x) / sc, TG + (v[1] - ground) / sc)
                         for k, v in d.items()}
    p = Pose(expr=pose.expr, gaze=pose.gaze, blink=pose.blink, head=pose.head,
             turn=pose.turn, lean=pose.lean, shift=pose.shift, squat=pose.squat,
             mouth=pose.mouth, hands=conv(pose.hands), grips=conv(pose.grips),
             wrist=pose.wrist, kinds=pose.kinds, feet=conv(pose.feet),
             elbows=pose.elbows, knees=pose.knees, hip_roll=pose.hip_roll)
    tile = Image.new("RGBA", (TW, TH))
    res = P.draw_actor(tile, name, TCX, TG, THREF, p, flip)
    body = tile.resize((round(TW * sc), round(TH * sc)), Image.Resampling.LANCZOS)
    ox, oy = x - TCX * sc, ground - TG * sc
    feet = [(ox + a[0] * sc, oy + a[1] * sc) for a in res["ankles"].values()]
    cine.actor(frame, body, (ox, oy), feet=feet, shadow=.92, wrap=.34)
    for side in audit:
        if side in pose.grips:
            got = (ox + res["grips"][side][0] * sc, oy + res["grips"][side][1] * sc)
            GRIP_ERR.append((name, side, round(math.dist(got, pose.grips[side]), 1)))
    def restamp(side):
        t2 = Image.new("RGBA", (TW, TH)); res["restamp"](t2, side)
        frame.alpha_composite(t2.resize(body.size, Image.Resampling.LANCZOS),
                              (round(ox), round(oy)))
    return restamp

def blink(f, off): return 1.0 if (f + off) % 89 in (0, 1) else 0.0
def walk_feet(x, ground, h, phase, amp=1.0):
    s = math.sin(phase); c = math.cos(phase)
    return {"left": (x - .07 * h + .10 * h * s * amp, ground - .02 * h - max(0, c) * .035 * h * amp),
            "right": (x + .07 * h - .10 * h * s * amp, ground - .02 * h - max(0, -c) * .035 * h * amp)}

EXPR = {
 "amin": [(0, "tracking"), (30, "wince"), (70, "suspicious"), (144, "neutral"),
          (196, "happy"), (252, "happy"), (300, "suspicious"), (318, "shocked"),
          (345, "sheepish"), (384, "tracking"), (452, "neutral"), (486, "happy")],
 "hassan": [(0, "tracking"), (40, "neutral"), (196, "suspicious"), (252, "tracking"),
            (262, "wince"), (292, "happy"), (318, "shocked"), (345, "deadpan"),
            (384, "tracking"), (486, "happy")],
 "souad": [(0, "tracking"), (60, "deadpan"), (196, "deadpan"), (300, "deadpan"),
           (384, "neutral"), (452, "happy"), (520, "happy")],
}

def render(fmt, f):
    shot, lf = SEQ.at(f)
    si = [s.name for s in SEQ.shots].index(shot.name)
    lname = SHOT_LAYOUT[si]; L = LAY[fmt][lname]; W, H = LAY[fmt]["size"]
    cine = cinema(fmt, lname); frame = cine.start(); t = f / FPS
    if lname == "up":
        cx, cy = L["crack"]
        props2.draw_drip(frame, t, (cx, cy), (cx, H - 30), period=.8,
                         scale=(3.0 if fmt == "H" else 3.4) * K, splash=False)
        push = 1 - .07 * smooth(lf / shot.frames)
        cw, ch = round(W * push), round(H * push)
        frame = frame.crop(((W - cw) // 2, (H - ch) // 2,
                            (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.Resampling.LANCZOS)
        return frame.convert("RGB")

    sx, sg, sh = L["souad"]; ax, ag, ah = L["amin"]; hx, hg, hh = L["hassan"]
    tx, tg, tw = L["table"]; glass_x = L["glass_x"]
    table_top = tg + (46 - 285) * tw / 348
    glass_w = tw * .30; glass_base = (glass_x, table_top)
    glass_rim_y = table_top + (25 - 213) * glass_w / 168
    umb_x, umb_y, umb_w = L["umb"]; plant_x, plant_g, plant_w = L["plant"]
    basin_x, basin_g, basin_w = L["basin"]
    umb_open, umb_tilt, umb_visible = 1.0, 0.0, False
    glass_tilt, glass_pos = 0.0, glass_base
    drip = None  # (start, end, period, scale)
    amin_pose = Pose(expr=choice(f, EXPR["amin"]), blink=blink(f, 3))
    hassan_pose = Pose(expr=choice(f, EXPR["hassan"]), blink=blink(f, 31))
    souad_pose = Pose(expr=choice(f, EXPR["souad"]), blink=blink(f, 57))
    amin_flip = hassan_flip = souad_flip = False
    restamps = []

    if si == 0:  # drip into tea
        drip = ((glass_x, L["drip_top"]), (glass_x, glass_rim_y + 4), .8, 2.6)
        amin_pose.gaze = (.5, -.8); amin_pose.head = -7
        amin_pose.hands = {"right": (ax + .30 * ah, ag - .66 * ah)}  # pointing up at leak
        amin_pose.kinds = {"right": "open"}
        hassan_pose.gaze = (-.6, -.7); hassan_pose.head = -6
        souad_pose.gaze = (.7, -.7); souad_pose.head = -6
        if lf > 62: amin_pose.lean = 4 * smooth(seg(lf, 62, 80)); amin_pose.gaze = (.4, .3)
    elif si == 2:  # umbrella opens
        umb_visible = True
        u = ease_out(seg(lf, 14, 52))
        umb_open = cl(lerp(.12, 1.0, back(seg(lf, 14, 58))), .05, 1.0)
        umb_y = lerp(tg - .12 * ah, L["umb"][1], u)
        umb_x = lerp(ax + .34 * ah, L["umb"][0], u)
        umb_tilt = 7 * math.sin(seg(lf, 40, 80) * math.pi) * (1 - seg(lf, 60, 92))
        amin_pose.squat = .05 * math.sin(seg(lf, 8, 30) * math.pi)
        amin_pose.gaze = (.3, -.6) if lf < 58 else (-.5, 0)
        amin_pose.head = -6 if lf < 58 else 3
        amin_pose.lean = -3 * u
        hassan_pose.gaze = (-.7, -.5); souad_pose.gaze = (.7, -.5)
        if lf > 58: drip = ((L["glass_x"], L["drip_top"]),
                            (umb_x, umb_y - 338 * umb_w / 460 + 10), .8, 2.6)
    elif si == 3:  # runoff chase; lf 0..143
        umb_visible = True
        tilt_r = 15 * smooth(seg(lf, 4, 26))          # right edge down
        tilt_l = -30 * smooth(seg(lf, 66, 88))        # swing to left edge down
        tilt_back = 24 * smooth(seg(lf, 116, 134))    # back to right
        umb_tilt = tilt_r + tilt_l + tilt_back
        anch = props2.anchors("umbrella", (umb_x, umb_y), umb_w, open_frac=1, tilt=umb_tilt)
        edge_r, edge_l = anch["right_rim"], anch["left_rim"]
        amin_pose.gaze = (.6, -.4); amin_pose.head = -4
        if lf >= 74: amin_pose.gaze = (-.5, -.5)
        # basin: floor right -> under right edge -> foot-slide left -> stays left
        bx_r = edge_r[0]; bx_l = edge_l[0] + .06 * ah
        if lf < 30: basin_x = L["basin"][0]
        elif lf < 52: basin_x = lerp(L["basin"][0], bx_r, ease_out(seg(lf, 30, 52)))
        elif lf < 92: basin_x = bx_r
        elif lf < 116: basin_x = lerp(bx_r, bx_l, ease_out(seg(lf, 92, 116)))
        else: basin_x = bx_l
        basin_rim_y = basin_g + (63 - 194) * basin_w / 316
        if lf < 30:   # runoff on Hassan's head
            drip = (edge_r, (hx, hg - .97 * hh), .7, 2.3)
            hassan_pose.gaze = (0, -.9); hassan_pose.head = -8
            hassan_pose.squat = .04 * smooth(seg(lf, 8, 20))
        elif lf < 66:  # basin catches right runoff; Hassan proud, foot on basin
            drip = (edge_r, (basin_x, basin_rim_y), .7, 2.3)
            hassan_pose.gaze = (-.4, .4); hassan_pose.head = 4
            hassan_pose.feet = {"left": (basin_x - basin_w * .42, basin_g - .02 * hh),
                                "right": (hx + .08 * hh, hg - .02 * hh)}
            hassan_pose.lean = -5
        elif lf < 92:  # Amin tilts left: runoff on his own head
            drip = (edge_l, (ax + .10 * ah, ag - .97 * ah), .7, 2.3)
            amin_pose.squat = .05 * smooth(seg(lf, 74, 86))
            hassan_pose.gaze = (-.8, -.3); hassan_pose.head = -5
        elif lf < 116:  # Hassan foot-slides basin across the front
            drip = (edge_l, (ax + .10 * ah, ag - .97 * ah), .7, 2.3)
            hop = abs(math.sin(seg(lf, 92, 116) * math.pi * 3))
            hassan_pose.squat = .06 * hop; hassan_pose.lean = -8
            hassan_pose.feet = {"left": (basin_x - basin_w * .45, basin_g - .03 * hh),
                                "right": (hx + .10 * hh, hg - .02 * hh - .05 * hh * hop)}
            hassan_pose.gaze = (-.8, .5)
        else:  # tilt back right: drip splashes on floor, basin stranded left
            drip = (edge_r, (edge_r[0], basin_g), .7, 2.3)
            hassan_pose.gaze = (.8, .2); hassan_pose.head = 5
            amin_pose.gaze = (.7, .3)
    elif si == 4:  # plant solution
        umb_visible = True
        u = smooth(seg(lf, 6, 66))                    # Souad pushes plant to drip line
        plant_x = lerp(L["plant"][0], L["glass_x"], u)
        sx = lerp(L["souad"][0], L["glass_x"] - .40 * sh, u)
        ax = lerp(ax, ax - .12 * ah, smooth(seg(lf, 10, 50)))
        umb_x = umb_x - .11 * tw * smooth(seg(lf, 10, 50))
        if 6 < lf < 66:
            souad_pose.feet = walk_feet(sx, sg, sh, lf * .55)
            souad_pose.feet["right"] = (plant_x - plant_w * .52, plant_g - .02 * sh)
            souad_pose.lean = 9; souad_pose.squat = .03
            souad_pose.hands = {"left": (sx - .30 * sh, sg - .45 * sh),
                                "right": (sx + .30 * sh, sg - .45 * sh)}
            souad_pose.kinds = {"left": "open", "right": "open"}
            souad_pose.gaze = (.6, .5); souad_pose.head = 6
        else:
            souad_pose.gaze = (.5, -.3)
        glass_x = lerp(L["glass_x"], L["glass_x"] - .28 * tw, smooth(seg(lf, 20, 44)))
        glass_pos = (glass_x, table_top)
        c = smooth(seg(lf, 68, 92))                   # Amin closes umbrella
        umb_open = lerp(1.0, .12, c); umb_y = L["umb"][1] + .16 * ah * c
        umb_x = lerp(umb_x, ax + .32 * ah, c)
        umb_tilt = 10 * c
        amin_pose.gaze = (-.6, .3) if lf < 66 else (.3, -.6)
        hassan_pose.gaze = (-.7, .3)
        if lf < 68:
            drip = ((L["glass_x"], L["drip_top"]),
                    (umb_x, umb_y - 338 * umb_w / 460 + 10), .8, 2.6)
        else:
            soil_y = plant_g + (163 - 276) * plant_w / 236
            drip = ((L["glass_x"], L["drip_top"]), (plant_x, soil_y), .8, 2.6)
    elif si == 5:  # payoff: plant watered, Amin drinks
        plant_x = L["glass_x"]; glass_x = L["glass_x"] - .28 * tw
        sx = lerp(L["glass_x"] - .40 * sh, L["souad"][0], smooth(seg(lf, 6, 38)))
        ax = ax - .12 * ah
        soil_y = plant_g + (163 - 276) * plant_w / 236
        drip = ((L["glass_x"], L["drip_top"]), (plant_x, soil_y), .8, 2.6)
        u = smooth(seg(lf, 18, 42)); down = smooth(seg(lf, 74, 92))
        lift = u * (1 - down)
        mouth = (ax + .05 * ah, ag - .56 * ah)
        glass_pos = (lerp(glass_x, mouth[0], lift), lerp(table_top, mouth[1], lift))
        glass_tilt = -38 * lift
        amin_pose.head = -9 * lift; amin_pose.gaze = (.2, -.3)
        if lift > .02:
            ga = props2.anchors("glass", glass_pos, glass_w, tilt=glass_tilt, fill=.55)
            amin_pose.grips = {"right": ga["grip"]}
        hassan_pose.hands = {"left": (hx - .30 * hh, hg - .68 * hh),
                             "right": (hx + .30 * hh, hg - .68 * hh)}
        hassan_pose.kinds = {"left": "open", "right": "open"}
        hassan_pose.squat = .03 * abs(math.sin(lf * .18)) if lf > 42 else 0
        souad_pose.gaze = (.5, .2); souad_pose.head = 3

    # umbrella grip drives Amin's right hand whenever visible
    umb_anch = None
    if umb_visible:
        umb_anch = props2.anchors("umbrella", (umb_x, umb_y), umb_w,
                                  open_frac=umb_open, tilt=umb_tilt)
        amin_pose.grips = {**amin_pose.grips, "right": umb_anch["grip"]}
        amin_pose.kinds = {**amin_pose.kinds, "right": "grip"}

    # draw far -> near: souad, plant(back, only before push), amin, hassan,
    # table+glass, umbrella, basin, plant(front), drip
    r_souad = None
    if si < 4:
        r_souad = actor(frame, cine, "souad", sx, sg, sh, souad_pose, souad_flip,
                        audit=("right",))
    if si < 4:
        props2.draw_contact_shadow(frame, (plant_x, plant_g), plant_w)
        props2.draw_prop(frame, "plant", (plant_x, plant_g), plant_w, t=t)
    r_amin = actor(frame, cine, "amin", ax, ag, ah, amin_pose, amin_flip, audit=("right",))
    r_hassan = actor(frame, cine, "hassan", hx, hg, hh, hassan_pose, hassan_flip)
    props2.draw_contact_shadow(frame, (tx, tg), tw)
    props2.draw_prop(frame, "table", (tx, tg), tw, t=t)
    if si != 5 or glass_pos[1] >= table_top - 2:
        props2.draw_prop(frame, "saucer", (glass_x, table_top + 2), glass_w * 1.29, t=t)
    props2.draw_prop(frame, "glass", glass_pos, glass_w, fill=.55, tilt=glass_tilt, t=t)
    if si >= 4:
        r_souad = actor(frame, cine, "souad", sx, sg, sh, souad_pose, souad_flip,
                        audit=("right",))
    if si == 5 and "right" in amin_pose.grips: r_amin("right")
    if umb_visible:
        props2.draw_prop(frame, "umbrella", (umb_x, umb_y), umb_w,
                         open_frac=umb_open, tilt=umb_tilt, t=t)
        r_amin("right")
        if si in (2, 3) and umb_open > .9:
            side = "left" if umb_tilt < -6 else "right"
            props2.draw_canopy_bead(frame, t, (umb_x, umb_y), umb_w,
                                    open_frac=1, tilt=umb_tilt, side=side,
                                    period=.7, scale=1.1)
    if si >= 3:
        props2.draw_contact_shadow(frame, (basin_x, basin_g), basin_w)
        props2.draw_prop(frame, "basin", (basin_x, basin_g), basin_w,
                         fill=.35, tilt=3 * math.sin(t * 6) if si == 3 else 0, t=t)
    if si >= 4:
        props2.draw_contact_shadow(frame, (plant_x, plant_g), plant_w)
        props2.draw_prop(frame, "plant", (plant_x, plant_g), plant_w, t=t)
        if si == 4 and souad_pose.grips: r_souad("right")
    if drip:
        ImageDraw.Draw(frame, "RGBA").line([drip[0], drip[1]],
                                           fill=(185, 225, 230, 26), width=max(1, round(2 * K)))
        props2.draw_drip(frame, t, drip[0], drip[1], period=drip[2], scale=drip[3] * K)
    return frame.convert("RGB")

def focus_audit():
    out = {}
    for fmt in ("H", "V"):
        W, H = LAY[fmt]["size"]; L = LAY[fmt]["wide"]
        gx = L["glass_x"]; tw = L["table"][2]
        out[fmt] = {
          "glass": validate_focus((gx - .15 * tw, L["table"][1] - .45 * tw,
                                   gx + .15 * tw, L["table"][1] - .20 * tw), (W, H)),
          "umbrella": validate_focus((L["umb"][0] - L["umb"][2] / 2, L["umb"][1] - .74 * L["umb"][2],
                                      L["umb"][0] + L["umb"][2] / 2, L["umb"][1]), (W, H)),
          "plant": validate_focus((gx - L["plant"][2] / 2, L["plant"][1] - 1.22 * L["plant"][2],
                                   gx + L["plant"][2] / 2, L["plant"][1]), (W, H))}
    return out

def encode(fmt, path):
    W, H = LAY[fmt]["size"]; t0 = time.time()
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-f", "lavfi", "-i", "anullsrc=cl=stereo:r=48000",
           "-map", "0:v", "-map", "1:a", "-t", str(N / FPS),
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(path)]
    p = sp.Popen(cmd, stdin=sp.PIPE)
    for f in range(N):
        p.stdin.write(render(fmt, f).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: raise RuntimeError(f"ffmpeg {fmt} rc={p.returncode}")
    return {"format": fmt, "file": path.name, "frames": N, "fps": FPS,
            "size": [W, H], "seconds": round(time.time() - t0, 1),
            "bytes": path.stat().st_size}

STILLS = [12, 60, 120, 180, 228, 264, 300, 330, 372, 420, 468, 540]
def stills():
    (OUT / "stills").mkdir(exist_ok=True)
    for fmt in ("H", "V"):
        for f in STILLS:
            render(fmt, f).save(OUT / "stills" / f"{fmt}-{f:03d}.png")
    for fmt in ("H", "V"):
        W, H = LAY[fmt]["size"]; tw_ = 480 if fmt == "H" else 270
        th = round(tw_ * H / W); cols = 3; rows = math.ceil(len(STILLS) / cols)
        sheet = Image.new("RGB", (cols * tw_, rows * (th + 22)), (24, 24, 24))
        d = ImageDraw.Draw(sheet)
        for i, f in enumerate(STILLS):
            im = Image.open(OUT / "stills" / f"{fmt}-{f:03d}.png").resize((tw_, th))
            x, y = (i % cols) * tw_, (i // cols) * (th + 22)
            sheet.paste(im, (x, y + 22)); d.text((x + 6, y + 5), f"f{f} {f/FPS:.1f}s", fill=(255, 255, 160))
        sheet.save(OUT / f"contact-sheet-{fmt}.jpg", quality=88)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "stills"
    print(json.dumps({"shots": [(s.name, s.frames, s.purpose, s.focus) for s in SEQ.shots],
                      "events": SEQ.events, "frames": N, "focus": focus_audit()}, indent=1))
    if mode == "stills":
        t0 = time.time(); stills()
        print("stills_s", round(time.time() - t0, 1), "grip_err_max",
              max([e[2] for e in GRIP_ERR], default=None), sorted(GRIP_ERR, key=lambda e:-e[2])[:6])
    elif mode in ("render", "render-master"):
        from multiprocessing import Pool
        suf = "master" if mode == "render-master" else "light"
        dims = {"H": "1920x1080" if suf == "master" else "960x540",
                "V": "1080x1920" if suf == "master" else "540x960"}
        jobs = [(f, OUT / f"houma-the-leak-{f}-{dims[f]}-{suf}.mp4") for f in ("H", "V")]
        with Pool(2) as pool:
            res = pool.starmap(encode, jobs)
        (OUT / f"receipt-{suf}.json").write_text(json.dumps(
            {"title": "The Leak", "publishable": False, "audio": "silent-slot",
             "captions": "none", "workers": 2, "crf": 20, "preset": "veryfast",
             "results": res}, indent=1))
        print(json.dumps(res, indent=1))
