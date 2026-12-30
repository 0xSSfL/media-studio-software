"""Environment plate planning + regeneration checks
(Free Delivery generalization, playbook §3).

Sets are editable Blender worlds (cafe_build, exterior_world,
p3_street_world, p3_stair_world) rendered once as native plates; the
film animates 2D cast + projected props over them. This module turns a
loose dict spec (no rigid schema) into validated plate jobs + exact
commands, and compares a regenerated plate against its reference.
It never installs Blender and never overwrites a benchmark plate:
callers render into a work directory and compare first.
"""
from __future__ import annotations

import math
from pathlib import Path

# Observed authored settings (playbook §3); inspect the new camera
# before copying exposure/light direction.
PLATE_PRESETS = {
    "cafe": {"samples": 30, "bounces": 3, "exposure": -0.42,
             "view": "AgX - Medium High Contrast"},
    "exterior": {"samples": 24, "bounces": 4, "exposure": 0.10,
                 "view": "AgX - Medium High Contrast"},
    "street_proof": {"samples": 12, "bounces": 4, "exposure": 0.05,
                     "view": "AgX - Medium High Contrast"},
    "stair": {"samples": 8, "bounces": 3, "exposure": None,
              "view": "AgX - Medium High Contrast"},
}


def plate_jobs(spec):
    """spec: {scene, cameras:[{name, format}], samples?, threads?,
    preset?} -> list of job dicts with native size + command argv.
    Raises ValueError on a missing native camera (fail, never silently
    omit a locked shot)."""
    scene = spec.get("scene")
    cameras = spec.get("cameras") or []
    if not scene or not cameras:
        raise ValueError("spec needs scene and at least one native camera")
    preset = PLATE_PRESETS.get(spec.get("preset", ""), {})
    samples = int(spec.get("samples", preset.get("samples", 12)))
    threads = int(spec.get("threads", 2))
    jobs = []
    for cam in cameras:
        fmt = cam.get("format")
        if fmt not in ("H", "V"):
            raise ValueError(f"camera {cam.get('name')!r}: format must be H or V "
                             "(native camera, not a crop)")
        w, h = (1920, 1080) if fmt == "H" else (1080, 1920)
        jobs.append({
            "scene": scene, "camera": cam["name"], "format": fmt,
            "size": [w, h], "samples": samples, "threads": threads,
            "preset": preset,
            "anchors_required": ["supports[].front_uv (top-left UV)",
                                 "thresholds", "actor scale / head projection"],
        })
    return jobs


def stair_command(blender_bin, script, cameras, threads=2, samples=8):
    """Exact argv for p3_stair_render.py (packed .blend -> plates)."""
    return ["python3", str(script), *cameras,
            "--threads", str(threads), "--samples", str(samples)]


def compare_plate(regenerated, reference):
    """PSNR / mean-abs between a regenerated plate and its reference.
    JPEG + Blender/CPU version differences move pixels; a high PSNR
    with identical framing is regeneration evidence, not identity."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(regenerated).convert("RGB"), dtype=np.float64)
    b = np.asarray(Image.open(reference).convert("RGB"), dtype=np.float64)
    if a.shape != b.shape:
        return {"ok": False, "reason": f"shape {a.shape} != {b.shape}"}
    mse = float(((a - b) ** 2).mean())
    return {"ok": True, "shape": list(a.shape),
            "psnr_db": round(10 * math.log10(255 ** 2 / mse), 2) if mse else 999.0,
            "mean_abs": round(float(np.abs(a - b).mean()), 3),
            "max_abs": int(np.abs(a - b).max())}


def anchor_contract_ok(meta, width, height):
    """Minimal contract check on exported anchor JSON before acting
    code consumes it: supports present, UV inside the native plate."""
    supports = meta.get("supports") or []
    if not supports:
        return {"ok": False, "reason": "no supports[] in anchor meta"}
    bad = []
    for i, row in enumerate(supports):
        pair = row.get("front_uv") if isinstance(row, dict) else row
        if not pair or len(pair) != 2:
            bad.append(i)
            continue
        for u, v in pair:
            if not (-0.05 <= u <= 1.05 and -0.05 <= v <= 1.05):
                bad.append(i)
    return {"ok": not bad, "supports": len(supports), "bad": bad,
            "plate": [width, height]}
