"""Small renderer-agnostic directorial contract. Time is integer frames.
No compositor or rig replacement; evaluate before calling an existing renderer.
"""
from dataclasses import dataclass
from bisect import bisect_right

@dataclass(frozen=True)
class Shot:
    name: str
    frames: int
    purpose: str
    focus: str

class Sequence:
    def __init__(self, shots, events):
        self.shots=tuple(shots)
        if not self.shots or any(s.frames<=0 or not s.purpose or not s.focus for s in self.shots):
            raise ValueError("Each shot needs length, narrative purpose and focus")
        if len({s.name for s in self.shots})!=len(self.shots): raise ValueError("duplicate shots")
        self.starts=[0]
        for s in self.shots:self.starts.append(self.starts[-1]+s.frames)
        self.events=dict(events)
        if any(not isinstance(f,int) or not 0<=f<self.starts[-1] for f in self.events.values()):
            raise ValueError("event outside sequence")
    @property
    def frames(self):return self.starts[-1]
    def at(self, frame):
        if not 0<=frame<self.frames:raise IndexError(frame)
        i=bisect_right(self.starts,frame)-1
        return self.shots[i],frame-self.starts[i]
    def occurred(self, frame, event):return frame>=self.events[event]

def choice(frame,keys):
    """Discrete state; expression is held until intentional change."""
    if not keys or any(b[0]<=a[0] for a,b in zip(keys,keys[1:])):raise ValueError("keys must be strictly increasing")
    return keys[max(0,bisect_right([q[0] for q in keys],frame)-1)][1]

def validate_focus(box,size, minimum_fraction=.08, safe_margin=.02):
    """Screen-space audit of visible intended clue; not aesthetic certification.
    Use actual projected pixel bounds, not the requested target or grip.
    """
    x0,y0,x1,y1=box;w,h=size
    if w<=0 or h<=0 or x1<=x0 or y1<=y0:raise ValueError("invalid box")
    fraction=max((x1-x0)/w,(y1-y0)/h)
    contained=x0>=w*safe_margin and y0>=h*safe_margin and x1<=w*(1-safe_margin) and y1<=h*(1-safe_margin)
    return {"extent":fraction,"inside_safe_area":contained,"pass":contained and fraction>=minimum_fraction}


def alpha_edge(alpha, row_fraction, side="right", threshold=180):
    """Generic actual rendered-alpha contour anchor, in local pixel coordinates.
    alpha is a PIL L image. No dependency on a particular rig or character.
    Select row relative to occupied bounds, not requested geometry.
    """
    if not 0<=row_fraction<=1 or side not in ("left","right"):
        raise ValueError("invalid silhouette query")
    mask=alpha.point(lambda v:255 if v>threshold else 0)
    bounds=mask.getbbox()
    if bounds is None:raise ValueError("empty rendered silhouette")
    x0,y0,x1,y1=bounds;y=round(y0+row_fraction*(y1-y0-1))
    # Nearest occupied scanline if the selected row crosses a disjoint shape.
    rows=sorted(range(y0,y1),key=lambda i:abs(i-y))
    for yy in rows:
        bb=mask.crop((x0,yy,x1,yy+1)).getbbox()
        if bb:return (x0+bb[0] if side=="left" else x0+bb[2]-1,yy)
    raise ValueError("empty rendered silhouette")
