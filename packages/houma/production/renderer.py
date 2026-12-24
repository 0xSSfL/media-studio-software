#!/usr/bin/env python3
"""Houma renderer v2 — layered raster, IK-ish limbs, facial layers.

Fixes vs houma-anim/build_anim.py (see ../docs/DEFECT-REGISTER.md):
 H-01/02 Hassan free arms/legs, crate detachable (no special case)
 H-03 heads at cast resolution (~500px source), no sharpen
 H-05/06 limb stubs masked to bone segment; far arm behind torso; IK targets
 H-07 walk: planted foot stationary in world space during stance (no slide)
 H-08/09/10/11 props anchored to rendered grip point of grip hand, no dot
 H-15/16/17 clean plates only (no duplicate cart, real doorway, no mirror)
 H-20 contact shadow offset lower-left (sun upper-right)
 H-21/22 listeners blink, closed mouths, head turn to speaker; speaker mouth
         openness from voice-stem RMS envelope, continuous levels
Camera: per-shot plate + framing (wide/medium/close/insert/OTS-ish) with
slow push/pan implemented as crop window over the 1152x2048 plate; shots
differ by plate/framing/subject, not only crop scale.
"""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # packages/houma/ (was houma-excellence/)
ASSETS = ROOT / "assets-v2"
PLATES = ROOT / "environments" / "plates"
MAN = json.loads((ASSETS / "manifest.json").read_text())
PARTS = {(p["character"], p["part"]): p for p in MAN["parts"] if p.get("character")}
PROPS = {p["part"]: p for p in MAN["parts"] if p.get("character") == "props"}
W, H, FPS = 1080, 1920, 30
OUTL = (62, 32, 18)

_img_cache, _xf_cache, _plate_cache = {}, {}, {}

def part_img(char, part):
    k = (char, part)
    if k not in _img_cache:
        p = PARTS[k] if char else PROPS[part]
        _img_cache[k] = Image.open(ASSETS / p["file"]).convert("RGBA")
    return _img_cache[k]

def attach(char):
    return MAN["characters"][char]["front"]["attach_front"]

def ground_local(char):
    return MAN["characters"][char]["front"]["ground_y"]

# ---------- limb stub masking: keep pixels near the bone segment ----------
def masked_limb(char, part, a_name, b_name):
    """Arm/leg upper parts contain a torso stub opposite the bone; rotating
    the raw part swings the stub out (H-05). Keep only a capsule around
    joint A -> joint B (in part coordinates)."""
    k = ("mask", char, part)
    if k in _img_cache:
        return _img_cache[k]
    im = part_img(char, part).copy()
    p = PARTS[(char, part)]; piv = np.array(p["pivot_px"], float)
    at = attach(char)
    a = piv.copy()                                   # joint A at pivot
    b = piv + (np.array(at[b_name], float) - np.array(at[a_name], float))
    arr = np.asarray(im).copy()
    yy, xx = np.mgrid[0:arr.shape[0], 0:arr.shape[1]]
    ab = b - a; t = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) /
                            max((ab * ab).sum(), 1), 0, 1)
    d = np.hypot(xx - (a[0] + t * ab[0]), yy - (a[1] + t * ab[1]))
    # capsule radius ~ limb thickness; extend a little past A under torso
    arr[d > 26, 3] = 0
    out = Image.fromarray(arr)
    _img_cache[k] = out
    return out

# ---------- transformed part paste (pivot-anchored, cached) ----------
def paste_part(frame, im, pivot, pos, scale, angle_deg=0.0, flip=False):
    """Place im so its pivot lands at pos, scaled, rotated angle_deg
    (screen-clockwise positive). Returns nothing."""
    key = (id(im), round(scale, 2), round(angle_deg/2)*2, flip)
    xf = _xf_cache.get(key)
    if xf is None:
        src = im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
        px = (src.width - pivot[0]) if flip else pivot[0]
        nw, nh = max(1, round(src.width * scale)), max(1, round(src.height * scale))
        small = src.resize((nw, nh), Image.LANCZOS)
        pv = (px * scale, pivot[1] * scale)
        if abs(angle_deg) > 0.5:
            pad = int(max(nw, nh) * 0.75) + 4
            canvas = Image.new("RGBA", (nw + 2 * pad, nh + 2 * pad))
            canvas.alpha_composite(small, (pad, pad))
            rot = canvas.rotate(-angle_deg, resample=Image.BICUBIC,
                                center=(pv[0] + pad, pv[1] + pad))
            xf = (rot, pv[0] + pad, pv[1] + pad)
        else:
            xf = (small, pv[0], pv[1])
        if len(_xf_cache) > 4000:
            _xf_cache.clear()
        _xf_cache[key] = xf
    img, pvx, pvy = xf
    frame.alpha_composite(img, (round(pos[0] - pvx), round(pos[1] - pvy)))

def paste_named(frame, char, part, pos, scale, angle=0.0, flip=False, im=None):
    p = PARTS[(char, part)] if char else PROPS[part]
    paste_part(frame, im if im is not None else part_img(char, part),
               p["pivot_px"], pos, scale, angle, flip)

# ---------- 2-bone IK ----------
def ik(a, target, l1, l2, pole=(0, 1)):
    a = np.array(a, float); t = np.array(target, float)
    d = t - a; dist = min(np.hypot(*d), (l1 + l2) * 0.999)
    if dist < 1e-6:
        d = np.array([0.0, 1.0]); dist = 1.0
    u = d / np.hypot(*d)
    t = a + u * dist
    cos_a = np.clip((l1*l1 + dist*dist - l2*l2) / (2 * l1 * dist), -1, 1)
    ang = math.acos(cos_a)
    base = math.atan2(u[1], u[0])
    # choose elbow side toward pole
    cands = []
    for sgn in (1, -1):
        e = a + l1 * np.array([math.cos(base + sgn * ang),
                               math.sin(base + sgn * ang)])
        cands.append(e)
    pole_v = np.array(pole, float)
    elbow = max(cands, key=lambda e: float(np.dot(e - (a + t) / 2, pole_v)))
    return elbow, t

def seg_angle(v_from, v_to, a_pt, b_pt):
    """Rotation (deg, screen-clockwise) taking original bone v_from->v_to
    onto a_pt->b_pt."""
    o = math.atan2(v_to[1] - v_from[1], v_to[0] - v_from[0])
    n = math.atan2(b_pt[1] - a_pt[1], b_pt[0] - a_pt[0])
    return math.degrees(n - o)

# ---------- character ----------
class Char:
    """Pose state for one frame. Positions in screen px (1080x1920 space
    before camera crop is applied by caller via world->screen transform;
    here we render directly in frame space)."""
    def __init__(self, name, x, ground, height, flip=False):
        self.name, self.x, self.ground, self.h = name, x, ground, height
        self.flip = flip
        self.s = height / ground_local(name)
        at = attach(name); neck = MAN["characters"][name]["front"]["neck"]
        self.neck_local = np.array(neck, float)
        self.at = at
        # defaults: idle
        self.expr = "neutral"          # brows/eyes expression
        self.mouth_expr = "neutral"
        self.mouth_open = 0.0          # 0..1 speaker envelope
        self.speaking = False
        self.blink = 0.0               # 0 open .. 1 closed
        self.head_turn = 0.0           # -1 left .. 1 right (face layer shift)
        self.head_tilt = 0.0           # deg
        self.bob = 0.0                 # px, torso/head only (feet planted)
        self.lean = 0.0                # deg about hips
        self.hand_target = {}          # 'left'/'right' -> (x,y) screen or None
        self.hand_kind = {"left": "open", "right": "open"}  # open/grip/fist
        self.foot_target = {}          # 'left'/'right' -> (x,y) ankle screen
        self.foot_lift = {"left": 0.0, "right": 0.0}
        self.sitting = 0.0             # 0 stand .. 1 sit (hips lowered)
        self.cap_off = False           # amin: cap in hand beat
        self.gaze = 0.0                # pupil shift -1..1 (face shift small)
        self._grip_pos = {}

    def local(self, pt):
        """front-canvas local point -> screen (unposed reference)."""
        dx = (pt[0] - self.neck_local[0]) * self.s
        if self.flip:
            dx = -dx
        return np.array([self.x + dx,
                         self.ground - (ground_local(self.name) - pt[1]) * self.s])

    def joint(self, name):
        return self.local(self.at[name])

    def hip_center(self):
        hc = (self.joint("hip_left") + self.joint("hip_right")) / 2
        hc[1] += self.sitting * 0.16 * self.h
        return hc

    def draw_shadow(self, frame, strength=1.0):
        # cached blurred sprite (full-frame blur was 65% of render time)
        key = ("shadow", round(self.h / 20))
        spr = _img_cache.get(key)
        if spr is None:
            w = int(self.h * 0.40); hh = int(self.h * 0.10)
            spr = Image.new("RGBA", (w, hh), (0, 0, 0, 0))
            d = ImageDraw.Draw(spr)
            d.ellipse([w*0.08, hh*0.18, w*0.92, hh*0.82],
                      fill=(40, 26, 18, 135))
            spr = spr.filter(ImageFilter.GaussianBlur(9))
            _img_cache[key] = spr
        cx = self.x - self.h * 0.20   # lower-left (sun upper-right, H-20)
        cy = self.ground + self.h * 0.012
        frame.alpha_composite(spr, (round(cx - spr.width/2),
                                    round(cy - spr.height/2)))

    def _limb(self, frame, side, kind, a_pt, mid_pt, end_pt, hand_kind=None):
        """kind 'arm'|'leg'. Draws upper+lower(+hand/foot)."""
        at = self.at
        if kind == "arm":
            a_n, b_n, c_n = f"shoulder_{side}", f"elbow_{side}", f"wrist_{side}"
        else:
            a_n, b_n, c_n = f"hip_{side}", f"knee_{side}", f"ankle_{side}"
        up = masked_limb(self.name, f"{kind}-{side}-upper", a_n, b_n)
        ang1 = seg_angle(at[a_n], at[b_n], a_pt, mid_pt)
        if self.flip:
            ang1 = -ang1
        paste_named(frame, self.name, f"{kind}-{side}-upper", a_pt, self.s,
                    ang1, self.flip, im=up)
        ang2 = seg_angle(at[b_n], at[c_n], mid_pt, end_pt)
        if self.flip:
            ang2 = -ang2
        paste_named(frame, self.name, f"{kind}-{side}-lower", mid_pt, self.s,
                    ang2, self.flip)
        if kind == "arm":
            hk = hand_kind or self.hand_kind[side]
            part = f"hand-{side}-{hk}"
            # hand hangs along forearm direction, slight natural droop
            hang = ang2 + (10 if side == "left" else -10)
            paste_named(frame, self.name, part, end_pt, self.s, hang, self.flip)
            p = PARTS[(self.name, part)]
            gp = p.get("grip_point_px")
            if gp:
                # grip point in screen space (rotate offset from pivot)
                off = np.array([gp[0] - p["pivot_px"][0],
                                gp[1] - p["pivot_px"][1]]) * self.s
                if self.flip:
                    off[0] = -off[0]
                th = math.radians(hang if not self.flip else -hang)
                rot = np.array([[math.cos(th), -math.sin(th)],
                                [math.sin(th), math.cos(th)]])
                self._grip_pos[side] = end_pt + rot @ off
            else:
                self._grip_pos[side] = np.array(end_pt, float)
        else:
            # foot: toe toward facing direction, flat on ground unless lifted
            lift = self.foot_lift[side]
            fpart = f"foot-{side}"
            # foot artwork toes point left for left foot / right for right;
            # flip so both toes point in facing direction when walking
            toe_flip = self.flip if side == "right" else not self.flip
            # when standing front, keep natural outward toes
            if abs(end_pt[0] - self.x) < 0.05 * self.h and lift == 0:
                toe_flip = self.flip
            paste_named(frame, self.name, fpart,
                        (end_pt[0], end_pt[1] - lift), self.s,
                        -lift * 0.35, toe_flip)

    def solve_arm(self, side):
        at = self.at
        sh = self.joint(f"shoulder_{side}")
        sh[1] += self.bob + self.sitting * 0.16 * self.h
        l1 = np.hypot(*(np.array(at[f"elbow_{side}"]) - at[f"shoulder_{side}"])) * self.s
        l2 = np.hypot(*(np.array(at[f"wrist_{side}"]) - at[f"elbow_{side}"])) * self.s
        tgt = self.hand_target.get(side)
        if tgt is None:
            tgt = self.joint(f"wrist_{side}")
            tgt[1] += self.bob + self.sitting * 0.16 * self.h
        outward = -1 if (side == "left") != self.flip else 1
        elbow, wrist = ik(sh, tgt, l1, l2, pole=(outward * 0.35, 1.0))
        return sh, elbow, wrist

    def solve_leg(self, side):
        at = self.at
        hip = self.joint(f"hip_{side}")
        hip[1] += self.sitting * 0.16 * self.h
        l1 = np.hypot(*(np.array(at[f"knee_{side}"]) - at[f"hip_{side}"])) * self.s
        l2 = np.hypot(*(np.array(at[f"ankle_{side}"]) - at[f"knee_{side}"])) * self.s
        tgt = self.foot_target.get(side)
        if tgt is None:
            tgt = self.joint(f"ankle_{side}")
            if self.sitting > 0.5:   # feet forward on ground when seated
                tgt = np.array([hip[0] + ( -0.10 if side=="left" else 0.10) * self.h,
                                self.ground - 0.02 * self.h])
        fwd = 1 if not self.flip else -1
        knee, ankle = ik(hip, tgt, l1, l2, pole=(fwd * 0.85, 0.25))
        return hip, knee, ankle

    def draw(self, frame, shadow=True):
        if shadow:
            self.draw_shadow(frame)
        far, near = ("right", "left") if not self.flip else ("left", "right")
        # legs (far first), far arm behind torso (H-06)
        for side in (far, near):
            hip, knee, ankle = self.solve_leg(side)
            self._limb(frame, side, "leg", hip, knee, ankle)
        sh, el, wr = self.solve_arm(far)
        self._limb(frame, far, "arm", sh, el, wr)
        # torso (lean about hips, bob; feet unaffected)
        neck = self.local(self.neck_local)
        neck[1] += self.bob + self.sitting * 0.16 * self.h
        paste_named(frame, self.name, "torso", neck, self.s,
                    self.lean, self.flip)
        # near arm over torso
        sh, el, wr = self.solve_arm(near)
        self._limb(frame, near, "arm", sh, el, wr)
        # head stack: base + brows/eyes/mouth layers, turn = layer shift
        head_pos = neck + np.array([self.head_turn * 0.018 * self.h, 0])
        base = "head-no-accessory" if (self.cap_off and
                (self.name, "head-no-accessory") in PARTS) else "head-base"
        paste_named(frame, self.name, base, head_pos, self.s,
                    self.head_tilt + self.lean * 0.5, self.flip)
        # face layers share head-size canvas, pivot at head centre:
        # convert: centre offset from neck pivot in local coords
        hp = PARTS[(self.name, "head-base")]
        bp = PARTS[(self.name, f"brows-{self.expr}")]
        centre_off = (np.array(bp["pivot_px"]) - np.array(hp["pivot_px"])) * self.s
        if self.flip:
            centre_off[0] = -centre_off[0]
        face_pos = head_pos + centre_off + np.array(
            [self.head_turn * 0.028 * self.h + self.gaze * 0.010 * self.h, 0])
        eyes = None if self.blink > 0.5 else f"eyes-{self.expr}"
        layers = tuple(x for x in ((eyes,) if self.name=="taher" else (f"brows-{self.expr}", eyes)) if x)
        for layer in layers:
            paste_named(frame, self.name, layer, face_pos, self.s,
                        self.head_tilt, self.flip)
        if self.name == "taher":
            paste_named(frame, self.name, "accessory-glasses", face_pos,
                        self.s, self.head_tilt, self.flip)
        if self.blink > 0.5:
            # drawn closed-eye arcs at the eyes-neutral bbox (asset arcs
            # layer is unreliable for souad); outline colour, cast weight
            eb = part_img(self.name, "eyes-neutral").getbbox()
            ep = PARTS[(self.name, "eyes-neutral")]["pivot_px"]
            d = ImageDraw.Draw(frame)
            for fx in (0.27, 0.73):
                cx_l = eb[0] + (eb[2]-eb[0]) * fx
                cy_l = (eb[1] + eb[3]) / 2
                off = np.array([cx_l - ep[0], cy_l - ep[1]]) * self.s
                if self.flip: off[0] = -off[0]
                c = face_pos + off
                r = (eb[2]-eb[0]) * 0.13 * self.s
                d.arc([c[0]-r, c[1]-r*0.7, c[0]+r, c[1]+r*0.7],
                      start=15, end=165, fill=OUTL + (255,),
                      width=max(3, int(7*self.s)))
        # mouth: speaker openness scales mouth layer vertically around its
        # own centre; listener keeps small closed mouth (H-21/22)
        mouth = part_img(self.name, f"mouth-{self.mouth_expr}")
        mp = PARTS[(self.name, f"mouth-{self.mouth_expr}")]
        if self.speaking:
            open_scale = 0.30 + 0.85 * self.mouth_open
        else:
            open_scale = 0.55
        mk = ("mouth", self.name, self.mouth_expr, round(open_scale, 2))
        if mk not in _img_cache:
            # crop to mouth bbox, squash/stretch, paste back on same canvas
            bbox = mouth.getbbox()
            m = mouth.copy()
            if bbox:
                crop = mouth.crop(bbox)
                nh = max(2, round(crop.height * open_scale))
                crop = crop.resize((crop.width, nh), Image.LANCZOS)
                m = Image.new("RGBA", mouth.size)
                m.alpha_composite(crop, (bbox[0],
                                         bbox[1] + (bbox[3] - bbox[1] - nh) // 2))
            _img_cache[mk] = m
        paste_part(frame, _img_cache[mk], mp["pivot_px"], face_pos, self.s,
                   self.head_tilt, self.flip)

    def grip_pos(self, side):
        return self._grip_pos.get(side)

# ---------- props (anchored to grip, occlusion: prop under grip hand) ----
def draw_prop(frame, prop, grip_xy, scale, angle=0.0, flip=False):
    """Place prop so its grip pivot is at grip_xy. Caller draws grip hand
    AFTER prop for occlusion (hand slot over handle) — see draw order in
    episode builder: characters drawn, props drawn, then grip hands
    re-drawn on top via redraw_grip_hand."""
    p = PROPS[prop]
    paste_part(frame, part_img(None, prop), p["pivot_px"], grip_xy, scale,
               angle, flip)

def redraw_grip_hand(frame, char_obj, side):
    sh, el, wr = char_obj.solve_arm(side)
    at = char_obj.at
    ang2 = seg_angle(at[f"elbow_{side}"], at[f"wrist_{side}"], el, wr)
    if char_obj.flip:
        ang2 = -ang2
    hang = ang2 + (10 if side == "left" else -10)
    paste_named(frame, char_obj.name, f"hand-{side}-grip", wr, char_obj.s,
                hang, char_obj.flip)

# ---------- drawn props in cast style (key, drawer, envelope, tea...) ----
def draw_key(d, cx, cy, s, angle=0.0, color=(198, 160, 60)):
    """Simple brass key, s = length px."""
    th = math.radians(angle); u = np.array([math.cos(th), math.sin(th)])
    v = np.array([-u[1], u[0]])
    c = np.array([cx, cy], float)
    ring_c = c - u * s * 0.32
    r = s * 0.20
    d.ellipse([ring_c[0]-r, ring_c[1]-r, ring_c[0]+r, ring_c[1]+r],
              outline=OUTL, width=max(3, int(s*0.07)))
    d.ellipse([ring_c[0]-r, ring_c[1]-r, ring_c[0]+r, ring_c[1]+r],
              outline=color, width=max(2, int(s*0.045)))
    tip = c + u * s * 0.5
    d.line([tuple(ring_c + u*r*0.7), tuple(tip)], fill=OUTL,
           width=max(4, int(s*0.09)))
    d.line([tuple(ring_c + u*r*0.7), tuple(tip)], fill=color,
           width=max(2, int(s*0.055)))
    for f in (0.30, 0.46):
        p0 = c + u * s * f
        d.line([tuple(p0), tuple(p0 + v * s * 0.16)], fill=OUTL,
               width=max(3, int(s*0.07)))
        d.line([tuple(p0), tuple(p0 + v * s * 0.16)], fill=color,
               width=max(2, int(s*0.04)))

# ---------- plates / camera ----------
def plate(name):
    if name not in _plate_cache:
        _plate_cache[name] = Image.open(PLATES / name).convert("RGB")
    return _plate_cache[name]

_bg_cache = {}
def camera_frame(plate_name, cam):
    """cam = (cx, cy, zoom) in plate coords (1152x2048); zoom 1 = full
    plate height. Returns 1080x1920 RGBA frame (cached, quantized cam)."""
    cx, cy, zoom = cam
    key = (plate_name, round(cx/6), round(cy/6), round(zoom, 3))
    if key in _bg_cache:
        bg, view = _bg_cache[key]
        return bg.copy(), view
    im = plate(plate_name)
    vh = 2048 / zoom; vw = vh * 9 / 16
    x0 = min(max(cx - vw/2, 0), 1152 - vw); y0 = min(max(cy - vh/2, 0), 2048 - vh)
    crop = im.crop((int(x0), int(y0), int(x0+vw), int(y0+vh)))
    bg = crop.resize((W, H), Image.LANCZOS).convert("RGBA")
    view = (x0, y0, vw, vh)
    if len(_bg_cache) > 300: _bg_cache.clear()
    _bg_cache[key] = (bg, view)
    return bg.copy(), view

def plate_to_frame(pt, view):
    x0, y0, vw, vh = view
    return ((pt[0]-x0) / vw * W, (pt[1]-y0) / vh * H)

def plate_scale(view):
    return W / view[2]     # frame px per plate px


def draw_prop_at_grip(frame, prop, attach_name, grip_xy, scale, angle=0.0):
    """Place prop so named attach point (e.g. crate grip_left) is at grip_xy."""
    p = PROPS[prop]
    ap = np.array(p["attach_points"][attach_name], float)
    off = (np.array(p["pivot_px"], float) - ap) * scale
    th = math.radians(angle)
    rot = np.array([[math.cos(th), -math.sin(th)],[math.sin(th), math.cos(th)]])
    paste_part(frame, part_img(None, prop), p["pivot_px"],
               np.array(grip_xy, float) + rot @ off, scale, angle)
