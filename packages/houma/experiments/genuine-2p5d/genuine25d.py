#!/usr/bin/env python3
"""Houma genuine 2.5D experiment — own code only, no external engine.

Real 3D street geometry (boxes/quads, flat stylized materials, one sun)
rendered by a small deterministic software renderer (numpy/PIL):
perspective camera with dolly+pan, painter depth sort, projected contact
shadows, foreground occlusion. Approved Director cast (assets-v2 via
Houma's own renderer Char) animated as textured billboard planes inside
the 3D set — walk in depth, bag handover with shared grip, timed
reaction, wave. Compare: houma-2p5d-investigation/benchmark (depth-warp
parallax over photographic plate).
"""
import json, math, os, resource, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
HOUMA = HERE.parents[1]  # packages/houma (repo layout; was houma-excellence/)
sys.path.insert(0, str(HOUMA / "production"))
import renderer as R

W, H, FPS, DUR = 720, 1280, 30, 8.0
N = int(FPS * DUR)
FOCAL = 1320.0
SUN = np.array([-0.65, 0.80, -0.30]); SUN = SUN / np.linalg.norm(SUN)
OUTLINE = (62, 42, 34)

def clamp01(u): return min(1.0, max(0.0, u))
def ease(u): u = clamp01(u); return u * u * (3 - 2 * u)
def lerp(a, b, u): return a + (b - a) * u
def seg(t, a, b): return ease((t - a) / (b - a))

# ---------------- camera ----------------
class Cam:
    def __init__(self, pos, target):
        self.pos = np.array(pos, float)
        fwd = np.array(target, float) - self.pos
        self.fwd = fwd / np.linalg.norm(fwd)
        self.right = np.cross([0, 1, 0], self.fwd); self.right /= np.linalg.norm(self.right)
        self.up = np.cross(self.fwd, self.right)
    def project(self, p):
        d = np.array(p, float) - self.pos
        z = float(d @ self.fwd)
        if z < 0.3: return None
        x = float(d @ self.right); y = float(d @ self.up)
        return (W / 2 + FOCAL * x / z, H / 2 - FOCAL * y / z, z)
    def scale(self, z): return FOCAL / z  # px per world unit at depth z
    def cam_space(self, p):
        d = np.array(p, float) - self.pos
        return np.array([d @ self.right, d @ self.up, d @ self.fwd])
    def project_poly(self, pts):
        poly = [self.cam_space(p) for p in pts]
        out = []
        for i in range(len(poly)):
            a, b = poly[i-1], poly[i]
            ain, bin_ = a[2] >= 0.35, b[2] >= 0.35
            if bin_:
                if not ain:
                    u = (0.35-a[2])/(b[2]-a[2]); out.append(a+(b-a)*u)
                out.append(b)
            elif ain:
                u = (0.35-a[2])/(b[2]-a[2]); out.append(a+(b-a)*u)
        if len(out) < 3: return None
        return [(W/2+FOCAL*p[0]/p[2], H/2-FOCAL*p[1]/p[2], p[2]) for p in out]

# ---------------- 3D set ----------------
# quad: (4 world pts CCW seen from outside, base color, outline?)
QUADS = []
def quad(pts, color, outline=True):
    QUADS.append((np.array(pts, float), np.array(color, float), outline))
def box(x0, x1, y0, y1, z0, z1, c_front, c_side=None, c_top=None):
    c_side = c_side or tuple(int(v * 0.82) for v in c_front)
    c_top = c_top or tuple(min(255, int(v * 1.12)) for v in c_front)
    quad([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)], c_front)          # front (-z)
    quad([(x1,y0,z1),(x0,y0,z1),(x0,y1,z1),(x1,y1,z1)], c_side)           # back
    quad([(x0,y0,z1),(x0,y0,z0),(x0,y1,z0),(x0,y1,z1)], c_side)           # left
    quad([(x1,y0,z0),(x1,y0,z1),(x1,y1,z1),(x1,y1,z0)], c_side)           # right
    quad([(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)], c_top)            # top

def build_set():
    QUADS.clear()
    # ground: pavement warm, road strip centre, curb lines via thin quads
    for gz in range(-4,34,2):
        quad([(-9,0,gz),(9,0,gz),(9,0,gz+2),(-9,0,gz+2)], (188,166,136), outline=False)
        quad([(-1.35,0.01,gz),(1.35,0.01,gz),(1.35,0.01,gz+2),(-1.35,0.01,gz+2)], (148,142,134), outline=False)
    for z in range(-2, 34, 4):  # pavement slab seams
        quad([(-3.4,0.012,z),(3.4,0.012,z),(3.4,0.012,z+0.07),(-3.4,0.012,z+0.07)], (172,154,130), outline=False)
    # left buildings (facade x=-4.6 facing +x), varied warm plaster
    left = [(-2,7,7.5,(240,198,152)), (7,15,9.5,(246,216,178)), (15,24,8,(234,184,142)), (24,34,10,(242,208,172))]
    for z0,z1,h,c in left:
        box(-7,-3.4,0,h,z0,z1,c)
        for fy in (2.6,5.2,7.8):
            if fy+1.3 > h: continue
            for fz in np.arange(z0+1.2, z1-1.0, 2.6):
                quad([(-3.38,fy,fz),(-3.38,fy,fz+1.1),(-3.38,fy+1.4,fz+1.1),(-3.38,fy+1.4,fz)], (96,118,132))
                quad([(-3.38,fy+1.4,fz-0.08),(-3.38,fy+1.4,fz+1.18),(-3.38,fy+1.52,fz+1.18),(-3.38,fy+1.52,fz-0.08)], (250,244,230), outline=False)
    # right buildings (facade x=4.6 facing -x); hanout bay z 3.5..9.5
    right = [(-2,3.5,8,(244,212,176)), (9.5,18,9,(236,196,158)), (18,27,7.5,(248,222,190)), (27,34,9.5,(240,204,168))]
    for z0,z1,h,c in right:
        box(3.4,7,0,h,z0,z1,c)
        for fy in (2.8,5.6,8.0):
            if fy+1.3 > h: continue
            for fz in np.arange(z0+1.2, z1-1.0, 2.7):
                quad([(3.38,fy,fz+1.1),(3.38,fy,fz),(3.38,fy+1.4,fz),(3.38,fy+1.4,fz+1.1)], (100,122,136))
    # hanout: recessed shopfront, awning, sign board, counter, crates
    box(3.4,7,3.4,8.6,3.5,9.5,(244,224,196))                       # above shop
    quad([(3.42,0,3.5),(3.42,0,9.5),(3.42,3.4,9.5),(3.42,3.4,3.5)], (84,70,58))  # dark interior wall
    box(2.45,3.42,0,1.05,4.2,8.8,(178,128,84))                       # counter
    # awning sloped striped (alternating quads)
    for i in range(6):
        z0 = 4.2 + i*0.85
        c = (198,84,64) if i % 2 == 0 else (246,236,216)
        quad([(1.85,2.52,z0),(3.42,3.42,z0),(3.42,3.42,z0+0.85),(1.85,2.52,z0+0.85)], c)
    box(1.95,3.05,3.55,4.25,6.05,6.25,(38,110,104))                    # sign board (teal)
    # end building closing street
    box(-7,7,0,11,30,34,(228,200,168))
    for fx in np.arange(-6.5,6.5,2.6):
        for fy in (3,6,8.6):
            quad([(fx,fy,29.97),(fx+1.2,fy,29.97),(fx+1.2,fy+1.5,29.97),(fx,fy+1.5,29.97)], (98,120,134))
    # foreground pole left (occluder), wires, distant minaret-ish tower silhouette
    box(-2.09,-1.93,-0.6,7.5,-1.3,-1.14,(92,84,78))
    box(-2.32,-1.7,6.4,6.56,-1.27,-1.16,(92,84,78))
    box(-6.2,-5.2,0,15,33,34,(214,188,156))
    # orange crates by hanout + cart left midground
    box(2.35,3.05,0,0.55,8.9,9.7,(196,150,96)); box(2.4,3.0,0.55,1.02,8.95,9.65,(210,162,104))
    box(-3.25,-2.3,0.75,0.95,10.5,12.3,(150,104,66))
    box(-3.2,-2.35,0.95,1.25,10.6,12.2,(226,140,52))
    box(-3.15,-3.02,0,0.78,10.65,10.78,(90,64,44)); box(-2.5,-2.37,0,0.78,12.0,12.13,(90,64,44))                # oranges pile block

    # --- set dressing: hanout shelves, doors, trim, AC, trees ---
    shelf_cols=[(214,92,72),(88,150,120),(240,196,92),(96,130,190),(226,140,52),(170,110,180)]
    for i,sz in enumerate(np.arange(4.7,8.4,0.7)):
        for j,sy in enumerate((1.25,1.85,2.45)):
            box(3.16,3.42,sy,sy+0.42,sz,sz+0.55,shelf_cols[(i+j)%6])
    for dz in (1.0,10.5,19.0):  # left doors teal/brown
        quad([(-3.38,0,dz),(-3.38,0,dz+1.05),(-3.38,2.25,dz+1.05),(-3.38,2.25,dz)], (52,110,104) if dz<5 else (128,84,58))
    for dz in (12.0,21.0):      # right doors
        quad([(3.38,0,dz+1.05),(3.38,0,dz),(3.38,2.25,dz),(3.38,2.25,dz+1.05)], (140,92,62))
    quad([(-3.39,0,-2),(-3.39,0,30),(-3.39,0.55,30),(-3.39,0.55,-2)], (206,172,138), outline=False)
    quad([(3.39,0,30),(3.39,0,-2),(3.39,0.55,-2),(3.39,0.55,30)], (210,176,142), outline=False)
    box(-3.55,-3.30,4.6,5.15,9.0,9.8,(226,228,224))   # AC units
    box(3.30,3.55,5.0,5.55,14.0,14.8,(226,228,224))
    box(-3.55,-3.30,6.2,6.75,20.0,20.8,(220,222,218))
    # laundry line right upper
    quad([(3.35,6.6,15.2),(2.7,6.8,15.8),(2.7,6.25,15.8),(3.35,6.05,15.2)], (240,120,110), outline=False)
    quad([(3.35,7.0,19.2),(2.75,7.2,19.8),(2.75,6.65,19.8),(3.35,6.45,19.2)], (110,160,200), outline=False)

def shade(color, pts):
    n = np.cross(pts[1]-pts[0], pts[2]-pts[1]); ln = np.linalg.norm(n)
    if ln == 0: return tuple(int(v) for v in color)
    n = n/ln
    diff = max(0.0, float(n @ SUN))
    k = 0.86 + 0.30*diff
    return tuple(min(255, int(v*k)) for v in color)

# ---------------- character sprites (approved cast) ----------------
SPR = 720  # sprite canvas; char height 600, ground y=660, centre x=360
def planted_feet(c, dist, direction=1):
    L = 0.30 * c.h
    for idx, side in enumerate(("left","right")):
        u = (dist / L + idx) % 2.0
        if u < 1.0: rel = L/2 - u*L; lift = 0.0
        else:
            v = u-1.0; rel = -L/2 + ease(v)*L; lift = math.sin(v*math.pi)*0.07*c.h
        rel *= direction
        off = (-0.055 if side=="left" else 0.055)*c.h
        c.foot_target[side] = (c.x + rel + off, c.ground - 0.025*c.h)
        c.foot_lift[side] = lift

def sprite(name, t, flip, expr, gaze, head_turn, blink, bob=0.0, lean=0.0,
           walk_dist=None, hand_r=None, hand_l=None, grip_side=None, bag_angle=0.0,
           head_tilt=0.0):
    img = Image.new("RGBA", (SPR, SPR), (0,0,0,0))
    c = R.Char(name, SPR/2, 660, 600, flip=flip)
    c.expr = c.mouth_expr = expr; c.gaze = gaze; c.head_turn = head_turn
    c.blink = blink; c.bob = bob; c.lean = lean; c.head_tilt = head_tilt
    if walk_dist is not None:
        planted_feet(c, walk_dist, direction=-1 if flip else 1)
        swing = math.sin(walk_dist/(0.30*c.h)*math.pi)
        if hand_l is None:
            c.hand_target["left"] = (c.x - swing*0.15*c.h, c.ground-0.30*c.h)
    if hand_r: c.hand_target["right"] = hand_r
    if hand_l: c.hand_target["left"] = hand_l
    if grip_side: c.hand_kind[grip_side] = "grip"
    c.draw(img, shadow=False)
    if grip_side:
        gp = c.grip_pos(grip_side)
        R.draw_prop(img, "bag", gp, 0.34*c.h/730, angle=bag_angle)
        R.redraw_grip_hand(img, c, grip_side)
    return img

def paste_billboard(frame, cam, spr, wx, wz, height_world=1.72):
    """Character plane standing at (wx,0,wz); returns screen info."""
    base = cam.project((wx, 0, wz)); top = cam.project((wx, height_world, wz))
    if not base or not top: return None
    h_px = base[1] - top[1]
    w_px = h_px * (SPR/600) * (600/660) * 1.1
    # sprite: char height 600 of 720 canvas, ground at 660/720
    scale = h_px/600.0
    nw, nh = int(SPR*scale), int(SPR*scale)
    im = spr.resize((nw, nh), Image.LANCZOS)
    x = int(base[0] - nw/2); y = int(base[1] - 660*scale)
    frame.alpha_composite(im, (x, y))
    return base

def ground_shadow(frame, cam, wx, wz, r=0.55, alpha=150):
    pts = []
    for a in np.linspace(0, 2*math.pi, 20):
        p = cam.project((wx + r*math.cos(a) - 0.28, 0.02, wz + r*0.55*math.sin(a) + 0.18))
        if p: pts.append((p[0], p[1]))
    if len(pts) > 2:
        ov = Image.new("RGBA", (W,H), (0,0,0,0))
        ImageDraw.Draw(ov).polygon(pts, fill=(52,38,26,alpha))
        frame.alpha_composite(ov.filter(ImageFilter.GaussianBlur(5)))

SIGN_FONT = "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf"
def draw_sign(frame, cam):
    # sign board front face x=4.35 plane, z 4.3..8.7, y 3.55..4.25 -> project corners, paste warped text approx by bbox
    cs = [cam.project(p) for p in [(2.02,4.18,6.03),(2.98,4.18,6.03),(2.98,3.62,6.03),(2.02,3.62,6.03)]]
    if any(c is None for c in cs): return
    xs = [c[0] for c in cs]; ys = [c[1] for c in cs]
    bw, bh = int(max(xs)-min(xs)), int(max(ys)-min(ys))
    if bw < 30 or bh < 12: return
    txt = Image.new("RGBA", (bw*2, bh*2), (0,0,0,0))
    d = ImageDraw.Draw(txt)
    size = int(bh*1.15)
    try:
        font = ImageFont.truetype(SIGN_FONT, size)
        while d.textlength("حانوت", font=font) > bw*1.75 and size > 8:
            size -= 4; font = ImageFont.truetype(SIGN_FONT, size)
    except Exception: font = ImageFont.load_default()
    d.text((bw, bh), "حانوت", font=font, fill=(255,246,220,255),
           anchor="mm", direction="rtl", language="ar")
    txt = txt.resize((bw, bh), Image.LANCZOS)
    frame.alpha_composite(txt, (int(min(xs)), int(min(ys))))

def sky():
    arr = np.zeros((H, W, 3), np.uint8)
    top = np.array([126,184,222.]); bot = np.array([246,226,188.])
    for y in range(H):
        u = y/H; arr[y,:] = (top*(1-u)+bot*u).astype(np.uint8)
    return Image.fromarray(arr).convert("RGBA")


def sprite_hand(cam, wx, wz, height_world, target):
    """World target -> sprite-canvas hand coords for char at (wx,wz)."""
    base = cam.project((wx,0,wz)); top = cam.project((wx,height_world,wz))
    tp = cam.project(target)
    scale = (base[1]-top[1])/600.0
    return (SPR/2 + (tp[0]-base[0])/scale, 660 + (tp[1]-base[1])/scale)

def bag_sprite(angle=0.0):
    img = Image.new("RGBA", (SPR,SPR), (0,0,0,0))
    R.draw_prop(img, "bag", (SPR/2, 300), 0.34*600/730, angle=angle)
    return img

def paste_bag(frame, cam, spr, grip_world, height_world=1.70):
    base = cam.project((grip_world[0],0,grip_world[2]))
    top = cam.project((grip_world[0],height_world,grip_world[2]))
    gp = cam.project(grip_world)
    scale = (base[1]-top[1])/600.0
    nw = int(SPR*scale)
    im = spr.resize((nw,nw), Image.LANCZOS)
    frame.alpha_composite(im, (int(gp[0]-SPR/2*scale), int(gp[1]-300*scale)))

def render_frame(t):
    # motivated camera: dolly in + pan right following Amin to hanout, settle on pair
    u = seg(t, 0, 6.2)
    cam_pos = (lerp(-0.85, 0.25, u), lerp(2.05, 1.52, u), lerp(-6.2, -0.7, u))
    target = (lerp(-0.35, 1.20, u), lerp(1.55, 1.38, u), 7.0)
    cam = Cam(cam_pos, target)
    frame = sky(); d = ImageDraw.Draw(frame, "RGBA")
    # wires (screen-space lines between projected poles)
    for (a,b) in [((-2.01,6.9,-1.22),(3.4,7.6,9)), ((-2.01,6.5,-1.22),(-3.4,8.2,14)), ((3.4,7.6,9),(-3.4,8.6,22)), ((3.35,6.55,13.1),(1.2,7.0,15.2)), ((3.35,6.95,17.1),(1.4,7.3,19.2))]:
        pa, pb = cam.project(a), cam.project(b)
        if pa and pb: d.line([pa[:2], pb[:2]], fill=(70,60,54,160), width=2)
    # painter sort quads far->near
    items = []
    for pts, color, outline in QUADS:
        proj = cam.project_poly(pts)
        if proj is None: continue
        depth = float(np.mean([p[2] for p in proj]))
        items.append((depth, "quad", (proj, shade(color, pts), outline)))
    # characters world state
    walk_u = seg(t, 0.2, 3.6)
    amin_x = lerp(-1.25, 0.45, walk_u); amin_z = lerp(12.5, 5.45, walk_u)
    hassan_x, hassan_z = 1.78, 5.2
    # shared-grip bag: one world grip point, both hands anchored to it
    carry = (amin_x+0.42, 0.78, amin_z-0.05)
    meet = (1.14, 0.98, 5.32); hside = (2.16, 0.84, 5.12)
    if t < 3.9: bag_grip = carry
    elif t < 4.7:
        u = seg(t,3.9,4.7); bag_grip = tuple(lerp(carry[i],meet[i],u) for i in range(3))
    elif t < 4.95: bag_grip = meet
    elif t < 5.6:
        u = seg(t,4.95,5.6); bag_grip = tuple(lerp(meet[i],hside[i],u) for i in range(3))
    else: bag_grip = hside
    items.append((cam.project((amin_x,1,amin_z))[2], "amin", (amin_x, amin_z)))
    items.append((cam.project(bag_grip)[2]-0.01, "bag", bag_grip))
    items.append((cam.project((hassan_x,1,hassan_z))[2], "hassan", (hassan_x, hassan_z)))
    for tx,tz in ((-2.95,8.5),(-2.95,17.5),(2.95,22.0)):
        items.append((cam.project((tx,1,tz))[2], "tree", (tx,tz)))
    items.sort(key=lambda it: -it[0])
    # ground shadows after ground quads: draw before characters via depth hack
    shadows_done = False
    for depth, kind, data in items:
        if kind == "quad":
            proj, col, outline = data
            d.polygon([p[:2] for p in proj], fill=col+(255,))
            if outline: d.line([p[:2] for p in proj]+[proj[0][:2]], fill=OUTLINE+(140,), width=2)
        else:
            if not shadows_done:
                ground_shadow(frame, cam, amin_x, amin_z, 0.45)
                ground_shadow(frame, cam, hassan_x, hassan_z, 0.48)
                ground_shadow(frame, cam, 2.7, 9.3, 0.55, 80)
                d = ImageDraw.Draw(frame, "RGBA"); shadows_done = True
            if kind == "bag":
                paste_bag(frame, cam, bag_sprite(math.sin(t*2.2)*3), data)
                d = ImageDraw.Draw(frame, "RGBA"); continue
            wx, wz = data
            if kind == "tree":
                base = cam.project((wx,0,wz)); top = cam.project((wx,3.1,wz))
                if base and top:
                    th = base[1]-top[1]
                    d.line([(base[0],base[1]),(top[0],top[1]+th*0.35)], fill=(96,70,48,255), width=max(3,int(th*0.045)))
                    for dx,dy,r,c in ((0,0,0.34,(86,140,84)),(-0.20,0.14,0.24,(98,154,92)),(0.20,0.12,0.25,(76,128,78))):
                        cx,cy,rr = top[0]+dx*th, top[1]+dy*th, r*th
                        d.ellipse([cx-rr,cy-rr*0.82,cx+rr,cy+rr*0.82], fill=c+(255,), outline=OUTLINE+(120,), width=2)
                continue
            if kind == "amin":
                walking = 0.2 < t < 3.6
                dist = walk_u * 8.6 * 600/1.72/10  # sprite-px travel for gait
                # bag hand: carries low, offers toward Hassan (screen right in sprite)
                done = t >= 4.95
                hand_r = (sprite_hand(cam, wx, wz, 1.70, bag_grip) if not done
                          else (SPR/2+0.30*600, 660-0.32*600))
                hand_l = None
                if done:  # wave
                    wv = seg(t, 5.2, 5.6)
                    hand_l = (SPR/2 - 0.36*600 + math.sin(t*9)*16*wv,
                              660 - lerp(0.34, 0.82, wv)*600)
                spr = sprite("amin", t, False, "happy" if t > 3.6 else "neutral",
                             gaze=0.85, head_turn=0.7,
                             blink=1.0 if (t % 3.1) < 0.09 else 0.0,
                             bob=(-abs(math.sin(dist/(0.3*600)*math.pi))*8 if walking else math.sin(t*2.2)*2),
                             lean=3.0 if walking else 0.0,
                             walk_dist=(dist if walking else None),
                             hand_r=hand_r, hand_l=hand_l,
                             grip_side=(None if done else "right"))
                paste_billboard(frame, cam, spr, wx, wz, 1.70)
            else:
                reach = seg(t, 4.1, 4.7); hold = t >= 4.7
                expr = "neutral"
                if 3.9 < t < 4.95: expr = "suspicious"
                elif 4.95 <= t < 5.7: expr = "shocked"
                elif t >= 5.7: expr = "happy"
                if hold:
                    hand_r = sprite_hand(cam, wx, wz, 1.76, bag_grip)
                elif reach > 0:
                    rest = (hassan_x-0.38, 0.72, hassan_z)
                    tgt = tuple(lerp(rest[i], meet[i], reach) for i in range(3))
                    hand_r = sprite_hand(cam, wx, wz, 1.76, tgt)
                else:
                    hand_r = (SPR/2+0.30*600, 660-0.32*600)
                spr = sprite("hassan", t, True, expr, gaze=-0.85, head_turn=-0.7,
                             blink=1.0 if ((t+1.4) % 3.7) < 0.09 else 0.0,
                             bob=(math.sin(t*2.0)*2.5 - (7 if 4.95 <= t < 5.25 else 0)),
                             hand_r=hand_r, hand_l=(SPR/2-0.32*600, 660-0.30*600),
                             grip_side=("right" if hold else None),
                             head_tilt=(-5 if 4.95 <= t < 5.7 else 0))
                paste_billboard(frame, cam, spr, wx, wz, 1.76)
            d = ImageDraw.Draw(frame, "RGBA")
    draw_sign(frame, cam)
    return frame.convert("RGB")

def main():
    build_set()
    mode = sys.argv[1] if len(sys.argv) > 1 else "render"
    if mode == "stills":
        for t in (0.5, 2.2, 4.4, 5.2, 7.6):
            render_frame(t).save(HERE/f"still-{t:.1f}.jpg", quality=92)
            print("still", t)
        return
    outdir = HERE/"frames"; outdir.mkdir(exist_ok=True)
    for p in outdir.glob("*"): p.unlink()
    t0 = time.perf_counter(); cpu0 = time.process_time(); ft = []
    for f in range(N):
        a = time.perf_counter()
        render_frame(f/FPS).save(outdir/f"{f:04d}.jpg", quality=92)
        ft.append(time.perf_counter()-a)
    wall = time.perf_counter()-t0
    mp4 = HERE/"houma-genuine-2p5d-720x1280.mp4"
    subprocess.run(["ffmpeg","-y","-v","error","-framerate",str(FPS),"-i",str(outdir/"%04d.jpg"),
                    "-c:v","libx264","-pix_fmt","yuv420p","-crf","20","-preset","veryfast",
                    "-movflags","+faststart",str(mp4)], check=True)
    stats = dict(mode="genuine-2p5d-own-renderer", frames=N, duration_s=DUR,
                 resolution=f"{W}x{H}", fps=FPS, wall_s=round(wall,2),
                 cpu_s=round(time.process_time()-cpu0,2),
                 ms_per_frame_mean=round(1000*sum(ft)/N,1),
                 ms_per_frame_p95=round(1000*sorted(ft)[int(N*.95)],1),
                 peak_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),
                 mp4_bytes=mp4.stat().st_size,
                 frames_bytes=sum(p.stat().st_size for p in outdir.glob("*.jpg")),
                 quads=len(QUADS))
    (HERE/"metrics.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2))

if __name__ == "__main__":
    main()
