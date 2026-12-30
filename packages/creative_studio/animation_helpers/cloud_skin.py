"""Small Atlantic Cel paint filter for existing RGBA cloud/fog masks.

No art generator, geometry engine, render or global state. The default
preserves all original alpha pixels exactly, including support planes,
transparent fringes, holes, handprints and cut-outs. Use cached tiles.
"""
import numpy as np
from PIL import Image

def paint_cloud(tile, kind='thick', seed=2411, preserve_alpha=True):
    """Return new RGBA painted tile at exact original dimensions.

    kind: thick, thin, upper, lower. A deterministic texture stays attached
    to the cloud's local coordinates as it moves. Default preserves alpha.
    """
    src=tile.convert('RGBA');w,h=src.size
    arr=np.asarray(src).copy(); alpha=arr[:,:,3].copy()
    if not np.any(alpha):return src.copy()
    yy,xx=np.mgrid[:h,:w].astype(np.float32)
    # Normalized lobe coordinates; use same visual scale across callers.
    X=xx*760/max(w,1);Y=yy*240/max(h,1)
    rng=np.random.default_rng(seed)
    def noise(ww,hh):
        a=rng.integers(0,256,(hh,ww),dtype=np.uint8)
        return np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.BICUBIC),dtype=np.float32)/255-.5
    n0,n1,n2,n3=noise(8,4),noise(22,7),noise(52,18),noise(118,41)
    f=.55*n0+.34*n1+.085*n2+.025*n3
    lobes=[(72,103,59,54),(123,77,49,48),(177,99,73,61),
           (235,64,54,52),(281,92,76,65),(347,63,67,51),
           (400,92,70,66),(461,69,54,55),(522,101,71,64),
           (580,80,47,43),(634,111,63,51),(697,116,46,44)]
    face=np.zeros((h,w),dtype=np.float32);weight=np.zeros_like(face)
    for cx,cy,rx,ry in lobes:
        dx=(X-cx)/rx;dy=(Y-cy)/ry;r2=dx*dx+dy*dy
        k=np.exp(-r2*1.25).astype(np.float32)
        norm=np.sqrt(np.clip(1-r2,0,1))
        l=np.clip(.55-.23*dx-.26*dy+.18*norm,0,1)
        face+=k*l;weight+=k
    top=np.clip(1-Y/(240*.88),0,1)
    light=np.clip(.24+.46*top+.42*face/np.maximum(weight,1e-5)+.44*f+.055*n2,0,1)
    cool=np.array((148,185,207),dtype=np.float32)
    warm=np.array((255,251,234),dtype=np.float32)
    if kind=='thin':
        cool=np.array((196,218,229),dtype=np.float32)
        warm=np.array((244,248,239),dtype=np.float32)
    col=cool[None,None,:]+(warm-cool)[None,None,:]*light[...,None]
    fluff=np.clip(.50+1.15*f+.25*n2,0,1)
    col+=(fluff-.50)[...,None]*np.array((14,12,9),dtype=np.float32)
    if kind=='lower':col-=np.array((4,2,0),dtype=np.float32)[None,None,:]
    arr[:,:,:3]=np.uint8(np.clip(col,0,255))
    # Optional slight upper-only silhouette texture; never modifies lower
    # support regions. Do not use for exact contact assets by default.
    if not preserve_alpha:
        top_weight=np.clip((125-Y)/55,0,1)
        shift=np.clip(np.rint(yy+(19*n1+11*n2)*top_weight*h/240),0,h-1).astype(np.int32)
        alpha=alpha[shift,xx.astype(np.int32)]
    arr[:,:,3]=alpha
    return Image.fromarray(arr,'RGBA')
