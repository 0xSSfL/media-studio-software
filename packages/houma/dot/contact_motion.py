"""Small renderer-independent contact-first authoring library.

Coordinates are plate/world 2D pixels, +x right, +y down. Degrees clockwise.
No physics engine, rig mutation, image drawing, or per-frame mutable state.
Contact poses are authored; impossible targets and discontinuities fail, not clamp.
"""
from __future__ import annotations
from dataclasses import dataclass
from bisect import bisect_right
from types import MappingProxyType
from typing import Literal
import math

XY = tuple[float, float]
Mode = Literal["plant", "roll", "swing"]


def distance(a: XY, b: XY) -> float:
    return math.hypot(b[0]-a[0], b[1]-a[1])


def _point(q: XY) -> XY:
    if len(q) != 2 or not all(math.isfinite(x) for x in q):
        raise ValueError("expected two finite coordinates")
    return float(q[0]), float(q[1])


def _frame(frame: int) -> None:
    if type(frame) is not int or frame < 0:
        raise ValueError("frame must be a nonnegative integer")


def _smooth(u: float) -> float:
    return u*u*(3-2*u)


def _lerp(a: float, b: float, u: float) -> float:
    return a+(b-a)*u


@dataclass(frozen=True)
class Transform:
    """Local pivot maps to xy; then scale/clockwise rotation transforms points."""
    xy: XY
    angle: float = 0.
    scale: float = 1.
    pivot_local: XY = (0., 0.)

    def __post_init__(self):
        object.__setattr__(self, "xy", _point(self.xy))
        object.__setattr__(self, "pivot_local", _point(self.pivot_local))
        if not math.isfinite(self.angle) or not math.isfinite(self.scale) or self.scale <= 0:
            raise ValueError("invalid rotation or scale")

    def point(self, local: XY) -> XY:
        dx, dy = ((u-v)*self.scale for u, v in zip(_point(local), self.pivot_local))
        a = math.radians(self.angle)
        c, s = math.cos(a), math.sin(a)
        return self.xy[0]+c*dx-s*dy, self.xy[1]+s*dx+c*dy


@dataclass(frozen=True)
class FootGeometry:
    """Artist-registered local coordinates at the actor's chosen display scale."""
    ankle: XY
    heel: XY
    toe: XY

    def __post_init__(self):
        for field in ("ankle", "heel", "toe"):
            object.__setattr__(self, field, _point(getattr(self, field)))
        if distance(self.heel, self.toe) <= 1e-8:
            raise ValueError("heel and toe must differ")


@dataclass(frozen=True)
class Phase:
    """[start,end] key interval; at shared boundary the next phase owns the frame.

    'plant': fixed pivot and orientation; 'roll': fixed heel/toe pivot, angle
    changes; 'swing': freely moves pivot along smooth travel/lift and angles.
    A straight support segment or floor is supplied by the shot author as named
    support points. Support surface collision and dynamic balance are NOT solved.
    """
    start: int
    end: int
    mode: Mode
    pivot_local: XY
    start_xy: XY
    end_xy: XY
    start_deg: float = 0.
    end_deg: float = 0.
    lift: float = 0.
    support: str | None = None

    def __post_init__(self):
        _frame(self.start); _frame(self.end)
        if self.end <= self.start:
            raise ValueError("phase must span at least one frame")
        if self.mode not in ("plant", "roll", "swing"):
            raise ValueError("unsupported contact phase")
        for field in ("pivot_local", "start_xy", "end_xy"):
            object.__setattr__(self, field, _point(getattr(self, field)))
        if not all(math.isfinite(x) for x in (self.start_deg, self.end_deg,self.lift)) or self.lift < 0:
            raise ValueError("invalid foot parameters")
        if self.mode == "swing":
            if self.support is not None:
                raise ValueError("swing foot cannot claim a support")
        elif not self.support or distance(self.start_xy,self.end_xy) > 1e-8 or self.lift != 0:
            raise ValueError("contact must hold one named, fixed support pivot")
        if self.mode == "plant" and self.start_deg != self.end_deg:
            raise ValueError("plant cannot change angle; author a roll instead")

    def transform(self, frame: int) -> Transform:
        _frame(frame)
        if not self.start <= frame <= self.end:
            raise ValueError("frame outside phase")
        u = (frame-self.start)/(self.end-self.start)
        e = _smooth(u)
        x = _lerp(self.start_xy[0], self.end_xy[0], e)
        y = _lerp(self.start_xy[1], self.end_xy[1], e)
        # Zero first derivative at lift-off and landing, unlike raw sine/parabola.
        if self.mode == "swing" and 0 < u < 1:
            y -= self.lift * math.sin(math.pi*u)**2
        return Transform((x,y), _lerp(self.start_deg,self.end_deg,e), 1., self.pivot_local)


@dataclass(frozen=True)
class FootSample:
    mode: Mode
    support: str | None
    transform: Transform
    ankle: XY
    heel: XY
    toe: XY

    @property
    def anchor(self) -> XY:
        return self.transform.xy


class FootTrack:
    """Contiguous exact contact/swing phases, with geometry continuity validation."""
    def __init__(self, geometry: FootGeometry, phases: list[Phase], fps: int = 24):
        if not phases or type(fps) is not int or fps <= 0:
            raise ValueError("foot track needs phases and positive integer fps")
        self.geometry, self.phases, self.fps = geometry, tuple(phases), fps
        self.starts = tuple(p.start for p in self.phases)
        points = (geometry.ankle, geometry.heel, geometry.toe)
        for p in self.phases:
            if p.mode == "roll" and all(distance(p.pivot_local,q)>1e-8 for q in points[1:]):
                raise ValueError("roll pivot must be registered heel or toe")
        for a,b in zip(self.phases, self.phases[1:]):
            if a.end != b.start:
                raise ValueError("foot phases must share boundary, no gap/overlap")
            at,bt=a.transform(a.end),b.transform(b.start)
            if any(distance(at.point(q),bt.point(q))>1e-6 for q in points):
                raise ValueError(f"foot discontinuity at frame {b.start}")

    def sample(self, frame: int) -> FootSample:
        _frame(frame)
        if frame < self.phases[0].start or frame>self.phases[-1].end:
            raise ValueError("frame outside foot track")
        p=self.phases[bisect_right(self.starts,frame)-1]
        t=p.transform(frame); g=self.geometry
        return FootSample(p.mode, p.support, t, t.point(g.ankle),t.point(g.heel),t.point(g.toe))

    def velocity(self, frame: int, point: Literal["heel","toe","ankle"]="ankle") -> XY:
        self.sample(frame)
        if point not in ("heel","toe","ankle"):
            raise ValueError("unsupported foot point")
        lo=max(self.phases[0].start,frame-1); hi=min(self.phases[-1].end,frame+1)
        a,b=getattr(self.sample(lo),point),getattr(self.sample(hi),point)
        return tuple((y-x)*self.fps/(hi-lo) for x,y in zip(a,b))


@dataclass(frozen=True)
class PropKey:
    frame: int
    xy: XY
    angle: float = 0.
    scale: float = 1.

    def __post_init__(self):
        _frame(self.frame)
        object.__setattr__(self, "xy", _point(self.xy))
        Transform(self.xy,self.angle,self.scale)


class PropTrack:
    """One shared prop transform. Named local anchors follow actual authored transform.

    Absolute frame sample is deterministic. Angles are intentionally unwrapped by
    author (e.g. 350->370, not 350->10). No shortest-angle surprise on turns.
    """
    def __init__(self, keys: list[PropKey], anchors: dict[str, XY], *, fps: int=24,
                 pivot_local: XY=(0.,0.)):
        if not keys or type(fps) is not int or fps <= 0:
            raise ValueError("prop track needs keys and positive integer fps")
        if any(b.frame<=a.frame for a,b in zip(keys,keys[1:])):
            raise ValueError("prop keys must increase strictly")
        self.keys=tuple(keys);self.frames=tuple(k.frame for k in keys)
        self.anchors=MappingProxyType({name:_point(xy) for name,xy in anchors.items()})
        self.fps=fps;self.pivot_local=_point(pivot_local)

    def sample(self, frame: int) -> Transform:
        _frame(frame)
        if frame<=self.frames[0]: a=b=self.keys[0];u=0
        elif frame>=self.frames[-1]: a=b=self.keys[-1];u=0
        else:
            i=bisect_right(self.frames,frame)-1;a,b=self.keys[i],self.keys[i+1]
            u=_smooth((frame-a.frame)/(b.frame-a.frame))
        return Transform(tuple(_lerp(x,y,u) for x,y in zip(a.xy,b.xy)),
                         _lerp(a.angle,b.angle,u), _lerp(a.scale,b.scale,u),self.pivot_local)

    def anchor(self, frame: int, name: str) -> XY:
        return self.sample(frame).point(self.anchors[name])

    def velocity(self, frame: int, name: str) -> XY:
        _frame(frame)
        lo=max(0,frame-1);hi=frame+1
        a,b=self.anchor(lo,name),self.anchor(hi,name)
        return tuple((y-x)*self.fps/(hi-lo) for x,y in zip(a,b))


@dataclass(frozen=True)
class AnchorBinding:
    """One authored contact interval (inclusive), not automatic ownership solver.

    Giver and receiver can bind different points on a single shared prop during
    the handover. Outside named interval the director owns the free limb pose.
    """
    prop: PropTrack
    anchor: str
    first_frame: int
    last_frame: int

    def __post_init__(self):
        _frame(self.first_frame); _frame(self.last_frame)
        if self.first_frame>self.last_frame or self.anchor not in self.prop.anchors:
            raise ValueError("invalid binding interval or missing prop anchor")

    def target(self, frame: int) -> XY | None:
        _frame(frame)
        if not self.first_frame <= frame <= self.last_frame:
            return None
        return self.prop.anchor(frame,self.anchor)


def solve_joint(start: XY, end: XY, first: float, second: float, pole_sign: int) -> XY:
    """Exact non-singular two-link IK; author sets branch, don't flip to hide errors."""
    start,end=_point(start),_point(end)
    if pole_sign not in (-1,1) or min(first,second)<=0 or not all(map(math.isfinite,(first,second))):
        raise ValueError("invalid segment length or pole branch")
    dx,dy=end[0]-start[0],end[1]-start[1];r=math.hypot(dx,dy)
    if not abs(first-second)+1e-8 < r < first+second-1e-8:
        raise ValueError(f"unreachable or singular link target (distance {r:g})")
    ux,uy=dx/r,dy/r
    along=(first*first-second*second+r*r)/(2*r)
    height=pole_sign*math.sqrt(max(0.,first*first-along*along))
    return start[0]+ux*along-uy*height,start[1]+uy*along+ux*height
