"""Native camera export recovered from the validated D31/D36 layered compositor.

Choose the output raster before encoding; never upscale an existing encoded
720p master. The input is the compositor's native stage. Source plate detail
and authored camera zoom still limit actual detail. Original valid camera
clamp/rounding is preserved; explicit geometry guards reject undersized stages.
"""
import math
import os
from PIL import Image

LOGICAL=(1280,720)
TARGETS={'720p':(1280,720),'1080p':(1920,1080)}

def output_size(target=None):
    target=target or os.environ.get('HOUMA_OUTPUT_SIZE','720p')
    if target not in TARGETS:
        raise ValueError(f"Unsupported output target {target!r}. Choose 720p or 1080p.")
    return TARGETS[target]

def _scale(frame, logical, target):
    w,h=logical
    if any(type(v) is not int or v<=0 for v in (w,h)):
        raise ValueError('logical stage must be positive integer dimensions')
    scale=frame.width//w
    if scale<1 or frame.size!=(w*scale,h*scale):
        raise ValueError('stage must use an identical integer density in both axes')
    out_w,out_h=output_size(target)
    if frame.width<out_w or frame.height<out_h:
        raise ValueError('native target requires a sufficiently dense composited stage; encoded frame upscaling is not supported')
    return scale

def _finite(*values):
    return all(type(v) in (int,float) and math.isfinite(v) for v in values)

def native_camera(frame,cx,cy,z,target=None,logical=LOGICAL):
    if not _finite(cx,cy,z) or z<1:
        raise ValueError('camera coordinates must be finite and zoom at least 1 for this fixed stage')
    w,h=logical
    scale=_scale(frame,logical,target)
    # Exactly the original logical camera geometry and integer rounding.
    ww=w/(2*z);hh=h/(2*z)
    cx=max(ww,min(w-ww,cx));cy=max(hh,min(h-hh,cy))
    box=tuple(round(v)*scale for v in (cx-ww,cy-hh,cx+ww,cy+hh))
    if box[2]<=box[0] or box[3]<=box[1]:
        raise ValueError('camera crop is empty after logical rounding')
    return frame.crop(box).resize(output_size(target),Image.Resampling.LANCZOS).convert('RGB')

def native_box(frame,box,target=None,logical=LOGICAL):
    if len(box)!=4 or not _finite(*box):
        raise ValueError('box must contain four finite logical coordinates')
    scale=_scale(frame,logical,target)
    if not (0<=box[0]<box[2]<=logical[0] and 0<=box[1]<box[3]<=logical[1]):
        raise ValueError('box must be inside the logical stage; render a wider stage instead of padding')
    native=tuple(round(v)*scale for v in box)
    if native[2]<=native[0] or native[3]<=native[1]:
        raise ValueError('camera crop is empty after logical rounding')
    return frame.crop(native).resize(output_size(target),Image.Resampling.LANCZOS).convert('RGB')
