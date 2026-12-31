"""Short native H+V proof render through the imported Dot pipeline.

Generic staging (no episode director/story): performance IK rig +
character_faces + character_look + props2 + cinema2 compositor +
exterior_weather, on the registered cast from HOUMA_ASSETS.

Honesty: the 9 Phase-2 Blender plates are missing from the handoff, so
the background is a LABELLED Phase-1 substitute plate (banner burned
into every frame) and audio is a silent slot. This proves the code
pipeline executes natively in both formats; it does not validate the
Phase-2 look and is never publishable.
"""
from __future__ import annotations

import ctypes.util
import importlib.metadata
import math
import os
import platform
import shutil
import subprocess as sp
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config  # noqa: E402
import job as jobmod  # noqa: E402

FPS = 24
NATIVE = {"H": (1920, 1080), "V": (1080, 1920)}
LABEL = "SUBSTITUTE PHASE-1 PLATE - NOT PHASE-2 - SILENT PROOF"
CAPTION = "برهان تقني صامت"


def _tree_hashes(root, suffixes=None):
    """Conservative source/asset hashes, addressed by relative path."""
    root = Path(root)
    return {p.relative_to(root).as_posix(): jobmod.sha256_file(p)
            for p in sorted(root.rglob("*"))
            if p.is_file() and (suffixes is None or p.suffix in suffixes)
            and "__pycache__" not in p.relative_to(root).parts}


def _runtime_config():
    """Effective tool and dependency configuration, not a claim of reproducibility."""
    packages = {}
    for name in ("Pillow", "numpy", "scipy"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    tools = {}
    for name in ("ffmpeg", "ffprobe", "inkscape"):
        exe = shutil.which(name)
        if exe:
            flag = "--version" if name == "inkscape" else "-version"
            tools[name] = {"sha256": jobmod.sha256_file(exe),
                           "version": sp.check_output([exe, flag], text=True, timeout=20).strip()}
        else:
            tools[name] = None
    fonts = {}
    for name, location in (
        ("latin", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("arabic", "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"),
    ):
        path = Path(location)
        fonts[name] = jobmod.sha256_file(path) if path.is_file() else None
    # librsvg/Cairo are native dependencies, and Inkscape/PNG atlas is a fallback.
    # Resolve actual installed shared-object bytes where Linux's loader cache lists them.
    loader = shutil.which("ldconfig")
    listing = sp.check_output([loader, "-p"], text=True, timeout=20) if loader else ""
    libraries = {}
    for name in ("rsvg-2", "cairo", "gobject-2.0"):
        soname = ctypes.util.find_library(name)
        matches = sorted({line.split("=>", 1)[1].strip() for line in listing.splitlines()
                          if soname and "=>" in line and line.split()[0] == soname})
        libraries[name] = {"soname": soname,
                           "installed_sha256": [jobmod.sha256_file(p) for p in matches if Path(p).is_file()]}
    from PIL import features
    return {"python": sys.version, "architecture": platform.machine(),
            "system": platform.system(), "packages": packages, "tools": tools,
            "fonts": fonts, "libraries": libraries,
            "pillow_layout": {name: features.version(name) for name in ("raqm", "freetype2", "webp")}}


def proof_spec(total_frames, shard_frames, *, cast=None, art=None,
               implementation=None, requirements=None, runtime=None):
    """A v2 proof job key includes exact input bytes; old v1 receipts invalidate.

    Hash cast art + manifest, base renderer sources, the actual substitute plate,
    optional prop atlas, and current Dot implementation/config. Inputs must be
    frozen during the job, not edited while workers render.
    """
    cast = Path(cast) if cast is not None else config.cast_root()
    art = Path(art) if art is not None else config.art_dir()
    implementation = Path(implementation) if implementation is not None else Path(__file__).resolve().parent
    requirements = Path(requirements) if requirements is not None else implementation.parent / "requirements.txt"
    plate = cast / "environments/plates/02-cafe-corner-evening.webp"
    # These reads fail honestly before any receipt is accepted.
    inputs = {
        "cast_manifest": jobmod.sha256_file(cast / "assets-v2/manifest.json"),
        "cast_art": _tree_hashes(cast / "assets-v2"),
        "base_renderer": jobmod.sha256_file(cast / "production/renderer.py"),
        "base_sources": _tree_hashes(cast / "production", {".py", ".json"}),
        "plate": jobmod.sha256_file(plate),
        "prop_atlas": _tree_hashes(art / "props2-atlas", {".png"}),
        "implementation": _tree_hashes(implementation, {".py", ".json", ".c"}),
        "requirements": jobmod.sha256_file(requirements),
        "runtime": _runtime_config() if runtime is None else runtime,
    }
    return {"kind": "houma-dot-proof/2", "fps": FPS, "frames": total_frames,
            "formats": {f: list(NATIVE[f]) for f in ("H", "V")},
            "plate": "substitute-phase1:02-cafe-corner-evening.webp",
            "audio": "silent-slot", "publishable": False,
            "shard_frames": shard_frames, "inputs": inputs}


def substitute_plate(fmt, cast=None):
    """Phase-1 plate fitted to the native raster (substitute, labelled)."""
    from PIL import Image
    cast = Path(cast) if cast else config.cast_root()
    src = cast / "environments/plates/02-cafe-corner-evening.webp"
    if not src.is_file():
        raise FileNotFoundError(f"substitute Phase-1 plate missing: {src}")
    im = Image.open(src).convert("RGB")
    w, h = NATIVE[fmt]
    if fmt == "V":
        return im.resize((w, h), Image.Resampling.LANCZOS), src.name
    band_h = round(im.width * h / w)
    top = max(0, (im.height - band_h) // 3)
    return im.crop((0, top, im.width, top + band_h)).resize(
        (w, h), Image.Resampling.LANCZOS), src.name


def _actor(frame, cinema, P, name, x, ground, height, pose, flip=False):
    """Director-style tile: draw_actor on a tile, composite via cinema2."""
    from PIL import Image
    tile = Image.new("RGBA", (840, 780))
    result = P.draw_actor(tile, name, 420, 690, 600, pose, flip)
    sc = height / 600
    body = tile.resize((round(840 * sc), round(780 * sc)),
                       Image.Resampling.LANCZOS)
    ox, oy = x - 420 * sc, ground - 690 * sc
    feet = [(ox + a[0] * sc, oy + a[1] * sc)
            for a in result["ankles"].values()]
    cinema.actor(frame, body, (ox, oy), feet=feet, shadow=.9, wrap=.32)
    return result


def _frame(fmt, index, cinema, P):
    import props2
    from exterior_weather import wet_cobbles
    from PIL import ImageDraw, ImageFont
    from performance import Pose
    w, h = NATIVE[fmt]
    t = index / FPS
    frame = cinema.start()
    wet_cobbles(frame, t, intensity=.8)
    if fmt == "H":
        ground, ah = .88 * h, .58 * h
        layout = {"souad": (.20 * w, ah * .92), "amin": (.47 * w, ah),
                  "hassan": (.76 * w, ah * .97)}
        table_xy, table_w = (.615 * w, ground), .20 * w
    else:
        ground, ah = .86 * h, .34 * h
        layout = {"souad": (.24 * w, ah * .92), "amin": (.55 * w, ah),
                  "hassan": (.84 * w, ah * .97)}
        table_xy, table_w = (.70 * w, ground), .34 * w
    wave = math.sin(t * 2 * math.pi * 1.2)
    blink = 1.0 if (index % 72) in (70, 71) else 0.0
    amin_h = layout["amin"][1]
    poses = {
        "souad": Pose(expr="tracking", gaze=(.6, 0), blink=blink,
                      head=2 * math.sin(t * 1.7)),
        "amin": Pose(expr="neutral", gaze=(-.4, 0), mouth=.45 + .4 * wave,
                     lean=2.5 * math.sin(t * 2.4),
                     hands={"left": (layout["amin"][0] - .22 * amin_h,
                                      ground - .92 * amin_h + 26 * wave)}),
        "hassan": Pose(expr="sheepish", gaze=(-.7, .2), blink=blink,
                       head=-3 + 2 * math.sin(t * 1.3)),
    }
    # grips/hands are tile-space for draw_actor; convert amin wave target.
    sc = amin_h / 600
    hx, hy = poses["amin"].hands["left"]
    poses["amin"].hands["left"] = (420 + (hx - layout["amin"][0]) / sc,
                                    690 + (hy - ground) / sc)
    for name in ("souad", "amin", "hassan"):
        x, height = layout[name]
        _actor(frame, cinema, P, name, x, ground, height, poses[name],
               flip=(name == "hassan"))
    props2.draw_contact_shadow(frame, table_xy, table_w)
    anchors = props2.draw_prop(frame, "table", table_xy, table_w, t=t)
    top = anchors["surface"]
    glass_w = table_w * .30
    props2.draw_prop(frame, "saucer", (top[0], top[1] + 2), glass_w * 1.29, t=t)
    props2.draw_prop(frame, "glass", (top[0], top[1]), glass_w,
                     fill=.55, tilt=2 * math.sin(t * 3), t=t)
    props2.draw_drip(frame, t, (top[0] + .3 * table_w, top[1] - .55 * h * .3),
                     (top[0] + .3 * table_w, top[1]), period=.8, scale=.8)
    d = ImageDraw.Draw(frame)
    d.rectangle([0, 0, w, 44], fill=(140, 20, 20, 235))
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
        cap_font = ImageFont.truetype(
            "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf", 40)
    except OSError:
        font = cap_font = ImageFont.load_default(size=26)
    d.text((w / 2, 22), LABEL, font=font, anchor="mm", fill=(255, 255, 255))
    cw = d.textlength(CAPTION, font=cap_font, direction="rtl", language="ar")
    y = h - (120 if fmt == "V" else 80)
    d.rounded_rectangle([w / 2 - cw / 2 - 22, y - 8, w / 2 + cw / 2 + 22, y + 54],
                        radius=16, fill=(18, 24, 28, 235))
    d.text((w / 2, y), CAPTION, font=cap_font, direction="rtl",
           language="ar", anchor="mt", fill=(251, 238, 202))
    return frame.convert("RGB")


_STATE = {}


def _init_worker():
    import performance as P
    from character_faces import mount
    from character_look import install
    mount(P)
    install(P, preset="cafe")
    _STATE["P"] = P
    _STATE["cinema"] = {}


def _render_shard(task):
    fmt, shard, out = task["fmt"], task["shard"], Path(task["out"])
    if "P" not in _STATE:
        _init_worker()
    from cinema2 import CinemaFrame
    if fmt not in _STATE["cinema"]:
        plate, _ = substitute_plate(fmt)
        _STATE["cinema"][fmt] = CinemaFrame(plate, preset="cafe",
                                            light=(-.7, -1))
    cinema, P = _STATE["cinema"][fmt], _STATE["P"]
    w, h = NATIVE[fmt]
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.mp4")
    proc = sp.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y",
                     "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                     "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
                     "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                     "-g", str(FPS), str(tmp)], stdin=sp.PIPE)
    t0 = time.perf_counter()
    for i in range(shard["start"], shard["end"]):
        proc.stdin.write(_frame(fmt, i, cinema, P).tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError(f"shard encode failed: {out}")
    tmp.replace(out)
    return {"fmt": fmt, "shard": shard, "file": str(out),
            "seconds": round(time.perf_counter() - t0, 3)}


def render_proof(out_dir, *, seconds=4, workers=4, shard_seconds=2):
    """Render native H+V proof; returns deterministic manifest + results."""
    import houma_finish
    import join_chunks
    import verify_delivery
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    total = int(seconds * FPS)
    spec = proof_spec(total, int(shard_seconds * FPS))
    shards = jobmod.plan_shards(total, spec["shard_frames"])
    man = jobmod.manifest(spec, shards)
    jobmod.write_json(out_dir / "job-manifest.json", man)
    tasks, skipped = [], []
    for fmt in ("H", "V"):
        for shard in shards:
            f = out_dir / "shards" / f"{fmt}-{shard['index']:02d}.mp4"
            if jobmod.shard_done(f, man["job_id"], shard):
                skipped.append(str(f))
            else:
                tasks.append({"fmt": fmt, "shard": shard, "out": str(f)})
    t0 = time.perf_counter()
    rendered = []
    if tasks:
        with ProcessPoolExecutor(max_workers=max(1, workers)) as pool:
            rendered = list(pool.map(_render_shard, tasks))
        # A concurrent source mutation must not bless newly written shards.
        if jobmod.job_id(proof_spec(total, spec["shard_frames"])) != man["job_id"]:
            raise RuntimeError("proof inputs changed during rendering; rerun from frozen inputs")
        for r in rendered:
            jobmod.write_receipt(r["file"], man["job_id"], r["shard"])
    shard_seconds_wall = round(time.perf_counter() - t0, 3)
    results = {"job_id": man["job_id"], "manifest": str(out_dir / "job-manifest.json"),
               "frames_per_format": total, "fps": FPS,
               "shards_rendered": len(rendered), "shards_skipped_resume": len(skipped),
               "shard_wall_seconds": shard_seconds_wall, "formats": {}}
    for fmt in ("H", "V"):
        files = [out_dir / "shards" / f"{fmt}-{s['index']:02d}.mp4" for s in shards]
        picture = out_dir / f"proof-{fmt}-picture.mp4"
        final = out_dir / f"proof-{fmt}.mp4"
        for p in (picture, final):
            if p.exists():
                p.unlink()
        join_chunks.join(files, picture,
                         "landscape" if fmt == "H" else "portrait", FPS, total)
        sp.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(picture),
                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                "-shortest", str(final)], check=True)
        audit = houma_finish.audit(final, expect="landscape" if fmt == "H"
                                   else "portrait", frames=total, fps=FPS)
        results["formats"][fmt] = {
            "file": str(final), "picture_file": str(picture),
            "sha256": jobmod.sha256_file(final),
            "bytes": final.stat().st_size, "audit_ok": audit["ok"],
            "decoded_frames": audit["video"]["decoded_frames"]}
    board = out_dir / "contact-sheet.jpg"
    native = (verify_delivery.compare_native(
        out_dir / "proof-H.mp4", out_dir / "proof-V.mp4", total, FPS, board)
        if all(f["audit_ok"] for f in results["formats"].values()) else {"ok": False})
    results["native_framing_ok"] = native["ok"]
    results["contact_sheet"] = str(board)
    results["publishable"] = False
    results["honesty"] = LABEL
    jobmod.write_json(out_dir / "proof-result.json", results)
    return results
