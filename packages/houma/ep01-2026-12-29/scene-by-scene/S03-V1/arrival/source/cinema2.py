"""Houma II — a tiny RGB compositing desk for an opaque plate and RGBA art.

The expensive part of the display curve, warm lamp halation and the locked film
stock is baked into each camera's plate only once. The same one-dimensional LUT
is available on the tiles; projected shadows use the actual animated silhouette,
not a fixed black ellipse. All position arguments are *scene pixels*. Keep one
CinemaFrame per plate; don't instantiate one per frame.
"""
from __future__ import annotations
import math
from functools import lru_cache
from pathlib import Path
from typing import Sequence
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

# Diffuse lamp from upper left. Contact ink is chromatic, never pure black.
_STOCK={
    'cafe': dict(key=(255,194,120), bounce=(116,170,171), contact=(50,39,48),
                 toe=(3.5,5.5,7.), roll=(5.,5.,5.), power=.995, contrast=1.035),
    'terrace': dict(key=(246,188,129), bounce=(127,176,197),contact=(32,39,56),
                 toe=(3.5,5.,7.5),roll=(5.,4.,2.), power=1.005,contrast=1.025),
    'street': dict(key=(250,184,113), bounce=(113,168,187),contact=(29,37,51),
                 toe=(2.5,4.5,7.),roll=(5.,4.,2.),power=1.005,contrast=1.04),
    'neutral': dict(key=(245,224,194),bounce=(149,165,174), contact=(42,42,49),
                    toe=(2.,2.,2.),roll=(3.,3.,3.),power=1.,contrast=1.0)
}
def _clip(x,a=0.,b=1.):return max(a,min(b,float(x)))
def _xy(v):return (round(v[0]),round(v[1]))
def _lerp(a,b,t):return a+(b-a)*t
def _smooth(t):return t*t*(3.-2.*t)
@lru_cache(maxsize=12)
def _stocklut(preset):
    s=_STOCK[preset]; x=np.arange(256,dtype=np.float32)/255
    # Symmetric film toe and shoulder, no hard clip in cast-red, copper and skin.
    c=(.5+(x-.5)*s['contrast'])
    out=[]
    for i in range(3):
        y=np.clip(c,0.,1.)**s['power'] * (255.-s['toe'][i]-s['roll'][i])+s['toe'][i]
        out.extend(np.int32(np.rint(y)).tolist())
    return out

def _curve_tile(tile,preset):
    if preset=='neutral':return tile
    r=tile.convert('RGB').point(_stocklut(preset)); r.putalpha(tile.getchannel('A'));return r

@lru_cache(maxsize=16)
def _contact_patch(radius,depth):
    W=2*radius+2;H=2*depth+2
    y,x=np.mgrid[-1.:1.:complex(H),-1.:1.:complex(W)]
    a=(np.exp(-2.4*(x*x+y*y))*np.clip(1-x*x-y*y,0,1))
    return Image.fromarray(np.uint8(255*a))

def _layer_mask(dst,color,mask,pos,opacity):
    if opacity<.995:mask=mask.point([round(i*max(0,opacity)) for i in range(256)])
    dst.paste(color+((255,) if dst.mode=='RGBA' else ()),_xy(pos),mask)

def _project_alpha(tile,foot_y,dirx,width_factor,depth):
    """Project silhouette onto a receding floor and return (local offset, alpha).
    Work at 1/3 linear resolution: subpixel feet stay attached while the cast
    silhouette gradually becomes penumbra. A constant-size blur intentionally
    remains behind a second tight contact layer."""
    W,H=tile.size
    r=3
    alpha=tile.getchannel('A').resize((max(1,round(W/r)),max(1,round(H/r))),Image.Resampling.BILINEAR)
    aw,ah=alpha.size;fy=foot_y/r
    k=width_factor*dirx
    def g(x,y): return x+k*(fy-y),fy-depth*(fy-y)
    xy=[g(x,y) for x in (0,aw) for y in (0,ah)]
    rad=max(1.,.007*max(aw,ah));pad=math.ceil(rad*3+2)
    lx,ly=math.floor(min(x for x,y in xy))-pad,math.floor(min(y for x,y in xy))-pad
    hx,hy=math.ceil(max(x for x,y in xy))+pad,math.ceil(max(y for x,y in xy))+pad
    # Invert equations x'=x+k(fy-y), y'=fy-depth(fy-y).
    # Transparency decreases further from contact (head gets transparent).
    top=round(max(0,fy-ah)); f_y=np.arange(ah,dtype=np.float32)[:,None]
    fade=np.clip(.55+.45*f_y/max(fy,1.),.35,1.)
    alpha=Image.fromarray(np.uint8(np.asarray(alpha)*fade))
    inv=(1,k/depth,lx+k*(ly-fy)/depth,0,1/depth,fy+(ly-fy)/depth)
    mask=alpha.transform((hx-lx,hy-ly),Image.Transform.AFFINE,inv,Image.Resampling.BILINEAR)
    mask=mask.filter(ImageFilter.GaussianBlur(rad)).resize(((hx-lx)*r,(hy-ly)*r),Image.Resampling.BILINEAR)
    return (lx*r,ly*r),mask

class CinemaFrame:
    """Static camera. start -> actor (repeat far to near) -> finish.

    Optional lamps=[(cx,cy,radius,strength)] in image fractions to add warm
    airborne glow; the midpoint remains clear. 'feet' means *foot soles* in
    scene pixels; optional one pair or sequence of pairs. If omitted, use
    bottom of the cutout's actual alpha. 'xy' is top-left of uncropped tile.
    """
    def __init__(self, plate, preset='cafe', light=(-.7,-1), lamps=(), seed=7917,
                 grade=.85, grain=.52, vignette=.097):
        if isinstance(plate,(str,Path)):plate=Image.open(plate)
        if preset not in _STOCK:raise ValueError('unknown location stock: '+str(preset))
        self.preset=preset; self.light=light; self.style=_STOCK[preset]
        im=plate.convert('RGB');w,h=im.size; self.size=im.size; self.grade=float(grade)
        if grade:
            cured=im.point(_stocklut(preset))
            im=Image.blend(im,cured,_clip(grade))
        ar=np.asarray(im,dtype=np.float32).copy()
        # X/Y tables only; do not retain full-resolution float intermediates.
        y,x=np.ogrid[:h,:w];nx=(x+.5)/w;ny=(y+.5)/h
        rr=((nx-.50)/.71)**2+((ny-.47)/.75)**2
        fac=1-vignette*_smooth(np.clip((rr-.26)/1.22,0,1))
        ar*=fac[...,None]
        for cx,cy,r,inten in lamps:
            z=((nx-cx)/(r*h/w))**2+((ny-cy)/r)**2
            q=np.exp(-2.8*z)*max(0,inten); warm=np.array(self.style['key'])/255.
            # glow over dark/bounced areas; avoid burning away the light source.
            ar+=(255.-ar)*q[...,None]*warm[None,None,:]*.23
        if grain:
            noise=np.random.default_rng(seed).normal(0,grain,(h,w)).astype(np.float32)
            ar+=noise[...,None]
        self._plate=Image.fromarray(np.uint8(np.clip(np.rint(ar),0,255))).convert('RGBA')
    def start(self):
        return self._plate.copy()
    def shadow(self,frame,tile,xy,feet=None,strength=1.,projected=True):
        x,y=xy;W,H=tile.size
        bbox=tile.getchannel('A').getbbox()
        if not bbox or strength<=0:return
        x0,y0,x1,y1=bbox;x+=x0;y+=y0
        if (x0,y0,x1,y1)!=(0,0,W,H):tile=tile.crop(bbox)
        bw,bh=tile.size
        if feet is None:feet=[(x+bw*.5,y+bh)]
        elif len(feet)==2 and isinstance(feet[0],(float,int,np.number)):feet=[feet]
        if not feet:return
        fx=sum(p[0] for p in feet)/len(feet);fy=max(p[1] for p in feet)
        # Bust-only shots shouldn't sprout a fixed ellipse at the image edge.
        if fy>frame.height+bh*.10 or fy<-2:return
        pr=.70 if self.preset=='cafe' else .52
        sw=.40 if self.preset=='cafe' else .31
        dirx=-self.light[0]/max(.001,abs(self.light[1]))
        oy=fy-y; strength=float(strength)
        if projected and bh>28:
            (ax,ay),m=_project_alpha(tile,oy,dirx,.60,.18)
            _layer_mask(frame,self.style['contact'],m,(x+ax,y+ay),.24*strength)
        # ambient grounding at center and tight shadows beneath both real feet.
        def sc(px,py,r,d,opacity):
            # Quantized radii for repeated actor sizes and stable texture.
            r=max(2,2*round(r/2));d=max(1,2*round(d/2));m=_contact_patch(r,d)
            _layer_mask(frame,self.style['contact'],m,(px-r,py-d),opacity*strength)
        sc(fx,fy+.0015*bh,.33*bw,.023*bh,.23)
        for px,py in feet:
            sc(px,py+bh*.001,.083*bh,.012*bh,.45 if len(feet)>1 else .37)
    def actor(self,frame,tile,xy,feet=None,shadow=1.,wrap=.45,curve=True):
        """Alpha cutout, unscaled; work on its *tight* bbox. Feet world coords."""
        if tile.mode!='RGBA':tile=tile.convert('RGBA')
        box=tile.getchannel('A').getbbox()
        if not box:return
        x,y=xy; x+=box[0]; y+=box[1]
        if box!=(0,0,*tile.size):tile=tile.crop(box)
        self.shadow(frame,tile,(x,y),feet,shadow)
        if curve and self.grade:tile=_curve_tile(tile,self.preset)
        if wrap>0:
            # Warm lens-side edge + cool counter bounce. Directional difference
            # between silhouette and a shifted copy, masked by the real edge.
            a=tile.getchannel('A'); r=max(1,min(5,round(tile.height*.004)))
            def sh(dx,dy):
                shift=Image.new('L',a.size,0);shift.paste(a,(dx,dy))
                return ImageChops.subtract(a,shift)
            sx=1 if self.light[0]<0 else -1
            edge=sh(sx*r,r).filter(ImageFilter.GaussianBlur(.55*r))
            edge=ImageChops.multiply(edge,a)
            op=.34*_clip(wrap)
            edge=edge.point([round(q*op) for q in range(256)])
            out=Image.composite(Image.new('RGB',tile.size,self.style['key']),tile.convert('RGB'),edge)
            cool=sh(-sx*r,0);cool=ImageChops.multiply(cool,a).point([round(q*.12*_clip(wrap)) for q in range(256)])
            out=Image.composite(Image.new('RGB',tile.size,self.style['bounce']),out,cool)
            out.putalpha(a);tile=out
        frame.alpha_composite(tile,_xy((x,y)))
    @staticmethod
    def finish(frame,foreground=None):
        if foreground is None:return frame
        if foreground.mode!='RGBA':raise ValueError('foreground must have explicit alpha')
        frame.alpha_composite(foreground)
        return frame

def poster_finish(im,*,seed=421,intensity=1.,focus=(.50,.47)):
    """A modest display print grade for one poster: edge falloff, subtle ink
    texture and local contrast. Original faces and contours are never redrawn."""
    im=im.convert('RGB');w,h=im.size
    lo=im.filter(ImageFilter.GaussianBlur(max(2,w*.003)))
    ar=np.asarray(im,dtype=np.float32); blur=np.asarray(lo,dtype=np.float32)
    d=np.clip(ar-blur,-26,26);ar=ar+.17*float(intensity)*d
    y,x=np.ogrid[:h,:w];nx=(x+.5)/w;ny=(y+.5)/h
    rr=((nx-focus[0])/.66)**2+((ny-focus[1])/.82)**2
    k=_smooth(np.clip((rr-.29)/1.15,0,1));ar*=1.-(.18*intensity*k)[...,None]
    # Remain temporal-coherent if the poster is used for a short hold.
    rng=np.random.default_rng(seed);g=rng.normal(0,1.3,(h,w)).astype(np.float32)
    ar+=float(intensity)*g[...,None]
    return Image.fromarray(np.uint8(np.clip(np.rint(ar),0,255)))
