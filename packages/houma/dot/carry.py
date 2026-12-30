"""Generalized shared carrying (Free Delivery generalization, playbook §4).

Episode code proved one case: Amin+Hassan, sofa, right hand each, stairs.
This layer generalizes the *authoring* around the same solver
(``p3_acting.carry_pair`` / ``_one`` / ``prestage_load``):

- any prop kind with projected grip anchors (sofa, crate, wardrobe, cart),
- 1..N carriers, each bound to a named grip anchor,
- load keyframes for lift / lower / rotate (yaw) / tilt (angle) / travel,
- grip transfer (handoff) between carriers over time,
- prestage feasibility for any anchors callable, before locking the prop.

Authored curves, not rigid-body physics. Weight reads through pre-lift
crouch, effort before displacement, lag, planted feet and recovery --
parameters of the solver, timed by the director. Unreachable goals are
reported in each block's residual/feet_error, never hidden by moving
the handle after solving.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ground import ground_y


def _cl(x, a=0.0, b=1.0):
    return max(a, min(b, float(x)))


def _smooth(u):
    u = _cl(u)
    return u * u * (3 - 2 * u)


@dataclass
class LoadKey:
    """One authored load state. t in seconds (absolute frame clock / fps)."""
    t: float
    base: tuple          # front foot-line centre, screen px
    width: float
    angle: float = 0.0   # screen tilt, +clockwise
    yaw: float = 0.0     # +right end toward camera
    lift: float = 0.0    # 0 resting .. 1 fully lifted (solver effort cue)
    effort: float = 0.5
    travel: float = 0.0  # carrier-end displacement px (foot reference)


@dataclass
class LoadTrack:
    """Keyframe interpolation with smoothstep between keys. Holds ends."""
    keys: list

    def __post_init__(self):
        self.keys = sorted(self.keys, key=lambda k: k.t)
        if not self.keys:
            raise ValueError("LoadTrack needs at least one key")

    def sample(self, t):
        ks = self.keys
        if t <= ks[0].t:
            return ks[0]
        if t >= ks[-1].t:
            return ks[-1]
        for a, b in zip(ks, ks[1:]):
            if a.t <= t <= b.t:
                u = _smooth((t - a.t) / max(1e-6, b.t - a.t))
                mix = lambda x, y: x + (y - x) * u
                return LoadKey(t=t,
                               base=(mix(a.base[0], b.base[0]),
                                     mix(a.base[1], b.base[1])),
                               width=mix(a.width, b.width),
                               angle=mix(a.angle, b.angle),
                               yaw=mix(a.yaw, b.yaw),
                               lift=mix(a.lift, b.lift),
                               effort=mix(a.effort, b.effort),
                               travel=mix(a.travel, b.travel))
        return ks[-1]


@dataclass
class Carrier:
    name: str
    anchor: str                 # grip anchor key on the prop
    h: float                    # drawn standing height px
    ground: object              # float | callable | ground object
    inward: int = 1             # +1 carrier left of load, -1 right of load
    glance: float = 0.0
    setback: float = 0.0


def prestage_general(anchors_fn, base, width, angle, yaw, carriers,
                     lift=1.0, grip_band=(0.144, 0.452)):
    """Choose a feasible load band BEFORE locking the prop (generalizes
    ``prestage_load`` beyond sofa/Amin/Hassan).

    ``anchors_fn(base, width, angle, yaw) -> {anchor: (x, y)}``.
    A grip is feasible when it sits between ``ground - grip_band[1]*h``
    and ``ground - grip_band[0]*h`` for its carrier (band measured on
    the Free Delivery cast; re-measure for other casts). Searches tilt
    then clamps base_y into the shared feasible interval.
    Returns (base, angle, anchors, feasible: bool)."""
    xx, yy = base
    d = float(angle)
    lo = hi = None
    anchors = None
    for i in range(9):
        anchors = anchors_fn((xx, 0.0), width, d, yaw)
        los, his = [], []
        for c in carriers:
            g = anchors[c.anchor]
            gy = ground_y(c.ground, g[0] - c.inward * 0.306 * c.h)
            los.append(gy - c.h * (grip_band[1] + 0.010 * (1 - _cl(lift))) - g[1])
            his.append(gy - c.h * (grip_band[0] + 0.062 * _cl(lift)) - g[1])
        lo, hi = max(los), min(his)
        if lo <= hi + 0.05 or i == 8:
            break
        # Signed error (as prestage_load): tilt toward the binding side.
        # Right carrier (inward=-1) binding low -> +angle lowers its grip.
        i_lo = los.index(lo); i_hi = his.index(hi)
        sign = 1.0 if carriers[i_lo].inward < carriers[i_hi].inward else -1.0
        err = sign * (lo - hi)
        span = max(0.14 * width, 1.0)
        d = max(-54.0, min(54.0, d + 0.9 * err / span * 57.2958))
    feasible = lo <= hi + 0.05
    by = min(max(yy, lo), hi) if lo <= hi else (lo + hi) * 0.5
    base2 = (xx, by)
    return base2, d, anchors_fn(base2, width, d, yaw), feasible


def carry_group(anchors, carriers, t, direction=1, lift=1.0, effort=0.75,
                travel=0.0, walk=1.0, foot_path=None, anchor_space=None):
    """Solve N carriers onto named grip anchors via p3_acting._one.

    Returns list[ActorBlock]; check block.residual / feet_error --
    nonzero means the authored target was unreachable (fix blocking,
    do not move the grip). Two-carrier sofa case is identical to
    ``carry_pair`` when carriers are Amin(left)/Hassan(right)."""
    import p3_acting as A
    blocks = []
    for i, c in enumerate(carriers):
        goal = anchors[c.anchor]
        blocks.append(A._one(
            c.name, c.inward, goal, c.ground, c.h, t,
            travel[i] if isinstance(travel, (tuple, list)) else travel,
            direction,
            lift[i] if isinstance(lift, (tuple, list)) else lift,
            effort[i] if isinstance(effort, (tuple, list)) else effort,
            c.setback, c.glance,
            foot_path[i] if isinstance(foot_path, (tuple, list)) else foot_path,
            anchor_space, walk, i))
    return blocks


@dataclass
class Transfer:
    """Grip handoff: anchor responsibility moves from one carrier to
    another over [t0, t1]. Weight 1 = fully holding. During overlap both
    solve to the same grip (shoulder-to-shoulder pass); the releasing
    carrier's effort/lift scale down with weight."""
    anchor: str
    from_carrier: str
    to_carrier: str
    t0: float
    t1: float

    def weights(self, t):
        u = _smooth((t - self.t0) / max(1e-6, self.t1 - self.t0))
        return {self.from_carrier: 1.0 - u, self.to_carrier: u}


def secondary_settle(t, t_event, amplitude=1.0, decay=2.2, freq=3.1):
    """Loose-part settle after a primary move (cushion, strap, door):
    damped oscillation starting at the event, zero before it. Authored,
    not simulated. Returns signed offset factor in [-amplitude, amplitude]."""
    import math
    dt = t - t_event
    if dt <= 0:
        return 0.0
    return amplitude * math.exp(-decay * dt) * math.sin(2 * math.pi * freq * dt)
