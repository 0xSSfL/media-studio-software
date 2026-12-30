"""Physical scale gate using the Studio's existing camera projection contract.
Use a known neutral standing silhouette and actual sole on the measured floor.
A passed numeric gate is not a substitute for comparing doors/furniture by eye.
"""
from dataclasses import dataclass
import math
from cafe_projection import project,ground,head_height

@dataclass(frozen=True)
class ScaleCheck:
    measured_height_m:float
    expected_height_m:float
    expected_pixel_height:float
    actual_pixel_height:float
    recommended_scale:float
    passed:bool

def check_actor_scale(camera,foot_px,head_top_px,resolution,expected_height_m,tolerance=.12):
    """Neutral standing pose, top and foot in native un-cropped plate pixels.
    Expected standing height is an art-direction input, not inferred age/canon.
    For an unusual pose use the same projected reference skeleton instead.
    Reproject/scale all contacts together; never scale just the actor layer.
    """
    w,h=resolution;x,y=foot_px
    if not all(math.isfinite(v) for v in (w,h,x,y,head_top_px,expected_height_m,tolerance)) or min(w,h,expected_height_m)<=0 or head_top_px>=y or not 0<=tolerance<1:
        raise ValueError('invalid scale reference')
    uv=(x/w,y/h);height=head_height(camera,uv,(x/w,head_top_px/h));f=ground(camera,uv)
    if not math.isfinite(height) or height<=0:raise ValueError('reference does not recover a positive vertical height')
    projected=project(camera,(f[0],f[1],expected_height_m));target=y-projected[1]*h;actual=y-head_top_px
    if not math.isfinite(target) or target<=0:raise ValueError('reference camera does not project a valid upright extent')
    return ScaleCheck(height,expected_height_m,target,actual,target/actual,abs(height/expected_height_m-1)<=tolerance)
