"""Execution planning: absolute clock, chunks, cache keys, checkpoints
(Free Delivery generalization, playbook §8).

Expensive Cycles time goes to reusable static plates; film frames are
CPU 2D/prop compositing streamed to libx264. Chunks use the absolute
frame clock (frame/fps), never chunk-local time, so ranges can render
in parallel, be replaced individually, and join by stream copy.
Existing shard receipts/resume live in ``job.py``; this module plans.
"""
from __future__ import annotations

import hashlib
import json


def chunk_plan(total_frames, chunk_frames, fps=24):
    """Non-overlapping [start, end) ranges on the absolute clock."""
    if total_frames <= 0 or chunk_frames <= 0:
        raise ValueError("frame counts must be positive")
    plan = []
    start = 0
    while start < total_frames:
        end = min(total_frames, start + chunk_frames)
        plan.append({"start": start, "end": end, "frames": end - start,
                     "t_start": start / fps, "t_end": end / fps})
        start = end
    return plan


def cache_key(kind, **params):
    """Quantized cache key: yaw to 1/6 degree (p3_props sprite rule),
    angle/width rounded, so near-identical transforms hit the cache
    while contact anchors stay continuous."""
    q = {}
    for k, v in sorted(params.items()):
        if k == "yaw":
            q[k] = round(float(v) * 6) / 6
        elif isinstance(v, float):
            q[k] = round(v, 3)
        else:
            q[k] = v
    raw = json.dumps({"kind": kind, **q}, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def checkpoint_manifest(files):
    """{path: sha256} for a milestone snapshot. Keep the previous
    snapshot until the new one verifies (playbook §12)."""
    out = {}
    for f in files:
        h = hashlib.sha256()
        with open(f, "rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                h.update(block)
        out[str(f)] = h.hexdigest()
    return out


def verify_checkpoint(manifest):
    """Re-hash and report per-file ok/missing/mismatch. Never deletes."""
    import pathlib
    report = {}
    for path, expected in manifest.items():
        p = pathlib.Path(path)
        if not p.is_file():
            report[path] = "missing"
        else:
            report[path] = "ok" if checkpoint_manifest([p])[path] == expected \
                else "mismatch"
    return report


def worker_budget(cpu_count, ram_gib, per_worker_gib=1.2):
    """Cap parallel shard workers by CPU and memory (process-local
    look preset/caches: shards are processes, not threads)."""
    by_ram = max(1, int(ram_gib // per_worker_gib))
    return max(1, min(cpu_count, by_ram))
