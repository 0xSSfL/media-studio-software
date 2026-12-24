#!/usr/bin/env python3
"""Own-code bounded 2.5D benchmark for Houma. NO external code executed.

Technique under test (written here, PIL/numpy/ffmpeg only):
 depth-warp multiplane parallax over the approved street plate
 (per-pixel horizontal shift proportional to an authored depth map:
  sky/roofs far -> pavement near, receding street right = farther),
 characters on the MG depth rate, extracted FG pole (environments
 fg-mask) on a faster rate for an occlusion pass, contact shadows.
Reuses only Houma's own production renderer Char/props (approved cast,
assets-v2, no redesign) for IK limbs / grip-anchored bag / gaze / blink.
Baseline mode: identical animation, zero camera, no FG pass, flat plate.
"""
import json, math, os, resource, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
HOUMA = HERE.parents[1]  # packages/houma (repo layout; was houma-excellence/)
sys.path.insert(0, str(HOUMA / "production"))
import renderer as R  # Houma's own renderer (Char, draw_prop, redraw_grip_hand)

W, H, FPS, DUR = 720, 1280, 30, 7.0
N = int(FPS * DUR)
GROUND = 1062

# ---------- plate + authored depth map ----------
plate = Image.open(HOUMA / "environments/plates/01-street-hanout-wide-day.webp").convert("RGB")
# overscan canvas so warp/pan never exposes an edge: 900x1600, crop window 720x1280
SRC = plate.resize((900, 1600), Image.LANCZOS)
SRC_ARR = np.asarray(SRC).astype(np.float32)
OX, OY = 90, 300  # crop origin in SRC at cam=0

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
# depth: 0.22 sky/roofs -> 1.0 near pavement (smoothstep over y), right
# receding street pulled farther, left buildings nearer.
t = np.clip((yy - 180) / 900.0, 0, 1)
depth = 0.22 + 0.78 * (t * t * (3 - 2 * t))
depth *= 1.0 - 0.35 * np.clip((xx - 430) / 290.0, 0, 1) * np.clip((760 - yy) / 500.0, 0, 1)
DEPTH = depth.astype(np.float32)
CHAR_RATE = float(DEPTH[GROUND, 360])  # characters ride local ground depth

def warp_frame(cam_x, push):
    """Sample SRC with depth-proportional shift + slight push-in."""
    cx, cy = W / 2, H / 2
    sx = OX + cx + (xx - cx) / push + cam_x * DEPTH
    sy = OY + cy + (yy - cy) / push
    xi = np.clip(np.rint(sx).astype(np.int32), 0, SRC.width - 1)
    yi = np.clip(np.rint(sy).astype(np.int32), 0, SRC.height - 1)
    return Image.fromarray(SRC_ARR[yi, xi].astype(np.uint8)).convert("RGBA")

# ---------- FG occluder: pole/tree extracted with the plate fg-mask ----------
mask = Image.open(HOUMA / "environments/masks/01-street-hanout-wide-fg-mask.png").convert("L")
fg_src = plate.convert("RGBA")
fg_src.putalpha(mask.resize(plate.size))
bbox = fg_src.getbbox()
pole = fg_src.crop(bbox)                       # pole + canopy, plate coords
pole = pole.resize((int(pole.width * 0.95), int(pole.height * 0.95)), Image.LANCZOS)
pole = pole.filter(ImageFilter.GaussianBlur(1.1))  # near-camera softness
# darken slightly: foreground silhouette against sunlit street
arr = np.asarray(pole).astype(np.float32); arr[..., :3] *= 0.94
pole = Image.fromarray(arr.astype(np.uint8))

# ---------- animation helpers (own code) ----------
def clamp01(u): return min(1.0, max(0.0, u))
def ease(u): u = clamp01(u); return u * u * (3 - 2 * u)
def lerp(a, b, u): return a + (b - a) * u
def seg(t, a, b): return ease((t - a) / (b - a))

def planted_feet(c, dist, direction=1):
    """Stance foot world-fixed, swing foot arcs. dist = px travelled."""
    L = 0.30 * c.h
    for idx, side in enumerate(("left", "right")):
        u = (dist / L + idx) % 2.0
        if u < 1.0:                       # stance: rel +L/2 -> -L/2 linear
            rel = L / 2 - u * L; lift = 0.0
        else:                             # swing: -L/2 -> +L/2, arced
            v = u - 1.0; rel = -L / 2 + ease(v) * L
            lift = math.sin(v * math.pi) * 0.07 * c.h
        rel *= direction
        off = (-0.055 if side == "left" else 0.055) * c.h
        c.foot_target[side] = (c.x + rel + off, c.ground - 0.025 * c.h)
        c.foot_lift[side] = lift

def soft_shadow(frame, cx, cy, w, alpha=110):
    spr = Image.new("RGBA", (int(w), int(w * 0.28)), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    d.ellipse([4, 4, spr.width - 4, spr.height - 4], fill=(40, 26, 18, alpha))
    spr = spr.filter(ImageFilter.GaussianBlur(7))
    frame.alpha_composite(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)))

def render(mode):
    """mode: 'parallax' | 'baseline'. Returns (frames_dir, stats)."""
    outdir = HERE / f"frames-{mode}"
    outdir.mkdir(exist_ok=True)
    for p in outdir.glob("*"): p.unlink()
    t0 = time.perf_counter(); cpu0 = time.process_time()
    frame_times = []
    for f in range(N):
        ft0 = time.perf_counter()
        t = f / FPS
        # camera: slow pan right + push-in (parallax only)
        cam = lerp(-58, 58, ease(t / DUR)) if mode == "parallax" else 0.0
        push = lerp(1.0, 1.07, ease(t / DUR)) if mode == "parallax" else 1.0
        frame = warp_frame(cam, push)
        # characters ride MG ground depth; push scales about frame centre
        def X(wx):  # world x -> screen
            return W / 2 + (wx - W / 2) * push - cam * CHAR_RATE
        def Y(wy):
            return H / 2 + (wy - H / 2) * push
        hs = push  # height scale

        # --- Amin walks in carrying the bag (0-2.6s), stops, offers it
        walk_u = seg(t, 0.15, 2.6)
        amin_x = lerp(82, 266, walk_u)
        amin = R.Char("amin", X(amin_x), Y(GROUND), 468 * hs)
        amin.gaze = 0.8; amin.head_turn = 0.7
        walking = 0.15 < t < 2.6
        if walking:
            dist = (amin_x - 82) * push
            planted_feet(amin, dist)
            amin.lean = 3.0
            amin.bob = -abs(math.sin(dist / (0.30 * amin.h) * math.pi)) * 0.012 * amin.h
            swing = math.sin(dist / (0.30 * amin.h) * math.pi)
            amin.hand_target["left"] = (amin.x - swing * 0.15 * amin.h,
                                        amin.ground - 0.30 * amin.h)
        amin.blink = 1.0 if (t % 3.1) < 0.09 else 0.0

        # --- Hassan waits by the hanout, reaches, reacts, receives
        hassan = R.Char("hassan", X(532), Y(GROUND - 6), 482 * hs, flip=True)
        hassan.gaze = -0.8; hassan.head_turn = -0.7
        hassan.blink = 1.0 if ((t + 1.4) % 3.7) < 0.09 else 0.0
        hassan.bob = math.sin(t * 2.0) * 0.004 * hassan.h  # idle breath

        # --- bag handover: one shared grip point, anchor switches at 3.55s
        meet = (X(400), Y(GROUND - 262))
        offer = seg(t, 2.7, 3.45)          # Amin extends bag to meet point
        receive = seg(t, 3.55, 4.5)        # Hassan pulls it to his side
        amin_bag_hand = (lerp(amin.x + 0.32 * amin.h, meet[0], offer),
                         lerp(amin.ground - 0.40 * amin.h, meet[1], offer))
        hassan_bag_hand = (lerp(meet[0], hassan.x - 0.34 * hassan.h, receive),
                           lerp(meet[1], hassan.ground - 0.44 * hassan.h, receive))
        reach = seg(t, 2.9, 3.5)
        hassan_reach = (lerp(hassan.x - 0.30 * hassan.h, meet[0], reach),
                        lerp(hassan.ground - 0.34 * hassan.h, meet[1], reach))

        if t < 3.55:   # Amin holds
            amin.hand_kind["right"] = "grip"; amin.hand_target["right"] = amin_bag_hand
            hassan.hand_target["right"] = hassan_reach
            holder, side = amin, "right"
        else:          # Hassan holds; Amin free to wave
            hassan.hand_kind["right"] = "grip"; hassan.hand_target["right"] = hassan_bag_hand
            wave = seg(t, 3.7, 4.1)
            amin.hand_target["left"] = (
                amin.x - 0.36 * amin.h + math.sin(t * 9) * 14 * wave,
                lerp(amin.ground - 0.34 * amin.h, amin.ground - 0.80 * amin.h, wave))
            holder, side = hassan, "right"

        # --- timed reactions: Hassan shocked on transfer, then happy;
        #     Amin happy throughout the offer, proud after.
        if t < 3.55:
            hassan.expr = hassan.mouth_expr = "suspicious" if t > 2.7 else "neutral"
            amin.expr = amin.mouth_expr = "happy"
        elif t < 4.25:
            hassan.expr = hassan.mouth_expr = "shocked"
            hassan.head_tilt = -5; hassan.bob -= 6  # startle hop (feet planted)
            amin.expr = amin.mouth_expr = "happy"
        else:
            hassan.expr = hassan.mouth_expr = "happy"
            hassan.head_tilt = math.sin((t - 4.25) * 6) * 3 * max(0, 1 - (t - 4.25))
            amin.expr = amin.mouth_expr = "happy"

        # crate grounded beside Hassan (static prop, contact shadow)
        crate_x, crate_y = X(618), Y(GROUND + 4)
        soft_shadow(frame, crate_x - 30 * hs, crate_y, 190 * hs, 130)

        R.paste_part(frame, R.part_img(None, "crate"),
                     R.PROPS["crate"]["pivot_px"], (crate_x, crate_y), 0.25 * hs)
        amin.draw(frame); hassan.draw(frame)
        # bag: anchored to holder's rendered grip, grip hand redrawn over it
        gp = holder.grip_pos(side)
        soft_shadow(frame, gp[0] - 30 * hs, Y(GROUND + 4), 120 * hs, 80)
        R.draw_prop(frame, "bag", gp, 0.34 * holder.h / 730,
                    angle=math.sin(t * 2.2) * 3)
        R.redraw_grip_hand(frame, holder, side)
        if t >= 3.55:  # Amin's waving hand stays over nothing; ensure drawn
            pass

        # --- FG occlusion pass: pole sweeps right->left in front (5.1-6.9s)
        if mode == "parallax" and t > 5.0:
            u = seg(t, 5.05, 6.95)
            px = lerp(W + 60, -pole.width - 40, u)
            frame.alpha_composite(pole, (int(px), int(-160 * push)))

        frame.convert("RGB").save(outdir / f"{f:04d}.jpg", quality=92)
        frame_times.append(time.perf_counter() - ft0)
    wall = time.perf_counter() - t0
    stats = dict(mode=mode, frames=N, wall_s=round(wall, 2),
                 cpu_s=round(time.process_time() - cpu0, 2),
                 ms_per_frame_mean=round(1000 * sum(frame_times) / N, 1),
                 ms_per_frame_p95=round(1000 * sorted(frame_times)[int(N * .95)], 1),
                 peak_rss_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1))
    # encode
    mp4 = HERE / f"houma-2p5d-{mode}-720x1280.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
                    "-i", str(outdir / "%04d.jpg"), "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "veryfast",
                    "-movflags", "+faststart", str(mp4)], check=True)
    stats["mp4_bytes"] = mp4.stat().st_size
    stats["frames_bytes"] = sum(p.stat().st_size for p in outdir.glob("*.jpg"))
    return stats

if __name__ == "__main__":
    modes = sys.argv[1:] or ["parallax", "baseline"]
    results = [render(m) for m in modes]
    prev = {}
    if (HERE / "metrics.json").exists():
        prev = {r["mode"]: r for r in json.loads((HERE / "metrics.json").read_text())}
    prev.update({r["mode"]: r for r in results})
    (HERE / "metrics.json").write_text(json.dumps(list(prev.values()), indent=2))
    print(json.dumps(results, indent=2))
