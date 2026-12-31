"""Minimal locomotion helper (Test-C friction fix).

No gait existed: entrances were x-lerp + bob with sliding feet.
walk_pose returns stance/swing ankle offsets + bob for a phase in
[0,1); stance foot is pinned (offset moves backward linearly with
body travel), swing foot arcs forward. Pure math, unit-tested.
Stride lengths derive from measured leg totals (docs/COMPOSITION-RECIPE.md).
"""
from __future__ import annotations
import math
STRIDE_H = {"amin": 0.16, "souad": 0.10, "hassan": 0.08, "taher": 0.18}
def walk_pose(phase: float, stride_h: float = 0.14, bob_h: float = 0.012):
    """phase cycles per two steps. Returns dict ankle offsets in h units
    (dx forward, dy up), bob, and which foot is stance."""
    p = phase % 1.0
    def foot(offset):
        q = (p + offset) % 1.0
        if q < 0.5:  # stance: pinned, travels back relative to body
            return (stride_h * (0.5 - q * 2) / 2, 0.0, True)
        s = (q - 0.5) * 2  # swing: arc forward
        return (stride_h * (s - 0.5) / 2, 0.035 * math.sin(math.pi * s), False)
    left, right = foot(0.0), foot(0.5)
    return {"left": left, "right": right,
            "bob_h": bob_h * abs(math.sin(2 * math.pi * p))}
def approach(distance_h: float, character: str = "amin"):
    """Steps/phases needed to cover distance_h at natural stride."""
    stride = STRIDE_H.get(character, 0.14)
    steps = max(1, round(distance_h / stride))
    return {"steps": steps, "phases": steps / 2, "stride_h": stride}
