"""Renderer-independent forearm continuity for macro insert hand sprites.

Sprite contract: the artist supplies its fingertip anchor and local cuff
offset, plus handedness and rotation. The cuff-to-frame extension shares the
same color, width and orientation. The hand contact point is never moved.
"""
from __future__ import annotations
import math
from PIL import Image, ImageDraw, ImageFilter

def cuff_position(anchor, local_offset, flip=False, angle=0.):
    x,y=local_offset
    if flip:x=-x
    a=math.radians(angle);c=math.cos(a);s=math.sin(a)
    return anchor[0]+x*c-y*s,anchor[1]+x*s+y*c

def draw_connected_forearm(frame,anchor,size,sleeve,*,flip=False,angle=0.,offset=(-.86,.034),stripe=False):
    if size<=0:raise ValueError("positive sprite size required")
    cuff=cuff_position(anchor,(offset[0]*size,offset[1]*size),flip,angle)
    direction=1 if flip else -1
    edge=(frame.width+size*.2 if flip else -size*.2,cuff[1]+direction*size*.08)
    # If cuff already off-screen, the existing sprite enters from the edge.
    if (flip and cuff[0]>=frame.width) or (not flip and cuff[0]<=0):return cuff
    mid=(cuff[0]+(edge[0]-cuff[0])*.48,cuff[1]+size*.07)
    # Houma's registered cast has thin brown limbs, not rubber-hose
    # long sleeves. Match that silhouette; the illustrated colored cuff
    # is only a small local accent, just behind the hand sprite.
    d=ImageDraw.Draw(frame,'RGBA')
    ink=(66,36,25,255);skin=(117,73,48,255)
    width=max(3,round(size*.085));pts=[edge,mid,cuff]
    d.line(pts,fill=ink,width=width+max(2,round(size*.024)),joint='curve')
    d.line(pts,fill=skin,width=width,joint='curve')
    rr=width*.58;d.ellipse((mid[0]-rr,mid[1]-rr,mid[0]+rr,mid[1]+rr),fill=skin,outline=ink,width=max(1,round(size*.012)))
    dx=cuff[0]-mid[0];dy=cuff[1]-mid[1];length=max(1.,math.hypot(dx,dy))
    start=(cuff[0]-dx/length*size*.13,cuff[1]-dy/length*size*.13)
    w=max(4,round(size*.18));d.line([start,cuff],fill=ink,width=w+2);d.line([start,cuff],fill=sleeve,width=w)
    return cuff
