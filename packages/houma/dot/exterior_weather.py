"""Optional image-space wet-cobble animation for the exterior establishing shot.
Calls never reconstruct a source photo or synthesize sound. Apply BEFORE
camera transform/occluding characters. Uses aspect-specific zones derived from
the native street plates. Atmospheric rain streaks can be composed separately.
"""
import math,random
from functools import lru_cache
from PIL import Image,ImageDraw
@lru_cache(maxsize=4)
def _seeds(vertical):
 r=random.Random(6191 if vertical else 6192);out=[]
 for k in range(62):
  y=.765+.228*(r.random()**.7) if not vertical else .69+.295*(r.random()**.77)
  x=r.uniform(.045,.94)
  # Ground is nearest to camera at bottom. Avoid side walls' lower corners.
  xn=(y-(.69 if vertical else .75))/(.31 if vertical else .25)
  if abs(x-.51)>(.13+.43*max(0,xn)):continue
  out.append((x,y,r.uniform(1.48,3.1),r.random(),r.uniform(.58,1.3)))
 return tuple(out)
def wet_cobbles(canvas,t,intensity=1.0):
 """Draw custom tiny elliptical puddle ripples; returns the same RGBA/RGB canvas."""
 w,h=canvas.size;v=h>w; overlay=Image.new('RGBA',(w,h));d=ImageDraw.Draw(overlay);k=min(1,max(0,intensity))
 if k<=0:return canvas
 for x,y,period,offset,fact in _seeds(v):
  life=(float(t)/period+offset)%1
  if life>.44:continue
  u=life/.44;persp=(y-(.68 if v else .71))/(.32 if v else .29)
  amp=round(75*k*math.sin(math.pi*u)**.68*(1-u*.39))
  radius=(.0040+.0115*max(0,persp)**1.35)*w*fact*(u**.7+.11);hh=radius*(.10+.13*max(0,persp))
  xx,yy=x*w,y*h
  if radius<2:continue
  c=(230,189,130,amp) if .4<x<.72 else (158,189,198,amp)
  wi=max(1,round(w/1400))
  d.arc((xx-radius,yy-hh,xx+radius,yy+hh),8,158,fill=c,width=wi)
  d.arc((xx-radius,yy-hh,xx+radius,yy+hh),199,329,fill=c,width=wi)
  if u>.36:
   q=.64;d.arc((xx-q*radius,yy-q*hh,xx+q*radius,yy+q*hh),15,151,fill=(*c[:3],round(amp*.52)),width=wi)
 if canvas.mode=='RGBA':canvas.alpha_composite(overlay)
 else:canvas.paste(overlay,mask=overlay.getchannel('A'))
 return canvas

@lru_cache(maxsize=2)
def _flow(v):
 from pathlib import Path
 import json
 name='exterior_terrace_'+('V' if v else 'H')+'.json'
 import sys; sys.path.insert(0,str(Path(__file__).resolve().parent))
 import config as _config
 p=_config.art_dir()/name
 if not p.is_file(): raise FileNotFoundError(f'terrace anchors missing: {p} (restore assets or rebuild plates)')
 return json.loads(p.read_text())['anchors']['overflow_path']

def mint_overflow(canvas,t,opacity=1.,windows=((50.75,54.55,1.),(65.65,68.,1.35))):
 """Delayed, registered overflow on the *actual* planter into its floor drain.
 Input is film-seconds, not shot-local time, before camera reframe/caption.
 windows=((start,end,speed),...) are editorial: pass your shot's windows;
 the defaults are the handoff episode's, kept only as a documented example.
 """
 phase=speed=None
 for start,end,sp in windows:
  if start<=t<=end:phase=t-start;speed=sp;break
 if phase is None:return canvas
 w,h=canvas.size; pts=[(u*w,v*h) for u,v in _flow(h>w)]
 seg=[math.dist(x,y) for x,y in zip(pts,pts[1:])];total=sum(seg);u=min(1,phase/1.38);u=u*u*(3-2*u)
 fade=min(1,(phase+.001)/.14)*min(1,max(0,(3.75-phase)/.55))*max(0,min(1,opacity))
 if fade<=0:return canvas
 def sub(length):
  p=[pts[0]];rest=length
  for a,b,l in zip(pts,pts[1:],seg):
   if rest>=l:p.append(b);rest-=l
   else:
    v=rest/max(.001,l);p.append((a[0]+(b[0]-a[0])*v,a[1]+(b[1]-a[1])*v));break
  return p
 prefix=sub(total*u); head=prefix[-1]
 # Small local tile, no full-resolution allocation. The dark wetting line is
 # embedded in the ceramic glaze, with a narrower broken blue-white glint.
 pad=max(7,round(w/115));x0=math.floor(min(x for x,y in pts))-pad;y0=math.floor(min(y for x,y in pts))-pad;x1=math.ceil(max(x for x,y in pts))+pad;y1=math.ceil(max(y for x,y in pts))+pad
 tile=Image.new('RGBA',(x1-x0,y1-y0));d=ImageDraw.Draw(tile);cross=max(1,w/680)
 def loc(p):return [(round(x-x0),round(y-y0)) for x,y in p]
 def color(rgb,a):return (*rgb,round(a*fade))
 pp=loc(prefix)
 if len(pp)>1:
  d.line(pp,fill=color((30,63,70),123),width=round(2.1*cross),joint='curve')
  d.line(pp,fill=color((118,179,190),154),width=max(1,round(1.16*cross)),joint='curve')
  for j in range(4):
   q=((phase*.69+j*.25)%1)*u
   if q>.9:continue
   p0=sub(total*q)[-1];p1=sub(total*min(u,q+.045))[-1]
   d.line(loc([p0,p1]),fill=color((219,234,220),203),width=max(1,round(.64*cross)))
 X,Y=loc([head])[0]
 if u<1:
  rad=1.25*cross;d.ellipse((X-rad,Y-rad*.73,X+rad,Y+rad*.72),fill=color((202,222,222),192))
 else:
  r=(((phase-1.38)%0.42)/.42)*4.4*cross;yy=r*.27
  if r>1:d.arc((X-r,Y-yy,X+r,Y+yy),0,298,fill=color((196,222,219),132),width=max(1,round(cross*.6)))
 if canvas.mode=='RGBA':canvas.alpha_composite(tile,(x0,y0))
 else:canvas.paste(tile,(x0,y0),tile.getchannel('A'))
 return canvas
