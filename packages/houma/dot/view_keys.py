"""Interpolate *artist-authored* compatible SVG path control curves.
This is a view-key helper, not automatic 3D rotation or an occlusion solver.
Never morph incompatible commands, arc flags, or redrawn topology blindly.
"""
import re,math
_RX=r'-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'

def blend_path(a,b,t):
    if not math.isfinite(t) or not 0<=t<=1:raise ValueError('blend fraction out of range')
    # Same SVG command sequence and number of values. Arc flags and relative
    # command topology require separate authored keys; do not interpolate arcs.
    sig=lambda p:re.sub(r'[\s,]+','',re.sub(_RX,'#',p))
    if sig(a)!=sig(b) or re.search('[Aa]',re.sub(_RX,'',a)):
        raise ValueError('incompatible view contours; use matching non-arc paths or separate authored exposure')
    vals=iter(float(x) for x in re.findall(_RX,b))
    return re.sub(_RX,lambda m:f'{float(m[0])+(next(vals)-float(m[0]))*t:.3f}',a)

def view_path(paths,u):
    """Front (0), authored 3/4 (.5), profile (1). Intermediate contour only."""
    if len(paths)!=3 or not math.isfinite(u) or not 0<=u<=1:raise ValueError('three view keys and u in [0,1] required')
    a,b=(paths[0],paths[1]) if u<=.5 else (paths[1],paths[2]);return blend_path(a,b,u*2 if u<=.5 else (u-.5)*2)
