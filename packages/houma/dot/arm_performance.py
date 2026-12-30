"""Reusable opt-in arm pose continuity, independent of contact and renderer."""
from __future__ import annotations
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class ArmPerformance:
    """Director-authored local elbow branch and optional unbound hand performance.
    The pose owns the elbow before, during and after attachment; a contact
    supplies position, not a discontinuous change in bend direction.
    open_amount 0=grasp, 1=relaxed extended shape, None=legacy free hand.
    hand_angle is the held prop-local angle, blended to the natural wrist.
    """
    elbow_pole:int|None=None
    open_amount:float|None=None
    hand_angle:float|None=None
    def __post_init__(self):
        if self.elbow_pole not in (None,-1,1): raise ValueError('invalid elbow branch')
        if self.open_amount is not None and not (math.isfinite(self.open_amount) and 0<=self.open_amount<=1): raise ValueError('invalid hand openness')
        if self.hand_angle is not None and not math.isfinite(self.hand_angle): raise ValueError('invalid hand angle')
    def branch(self,default,bound=None):
        if default not in (-1,1) or bound not in (None,-1,1):raise ValueError("invalid branch")
        if self.elbow_pole is not None and bound is not None and self.elbow_pole!=bound:
            raise ValueError('contact and authored elbow branch disagree; stage a transition deliberately')
        return self.elbow_pole if self.elbow_pole is not None else bound if bound is not None else default
    def angle(self,natural):
        if self.hand_angle is None or self.open_amount is None:return natural
        delta=(natural-self.hand_angle+180)%360-180
        return self.hand_angle+delta*self.open_amount
