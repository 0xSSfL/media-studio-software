import os,sys,json,math,functools
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageFont
import numpy as np
from scipy.io import wavfile
ROOT=Path(__file__).resolve().parent.parent;ART=ROOT/'art';OUT=ROOT/'output';os.environ['HOUMA_SOURCE']=str(Path(__file__).resolve().parent/'houma-excellence')
import performance as P
from performance import Pose
# New coworker registration uses exact baseline rig coordinates and independent art.
P._EYES['hamza']=P._EYES['amin'];P._SHOCK['hamza']=P._SHOCK['amin'];P._ORAL['hamza']=P._ORAL['amin']
from character_faces import mount
from character_look import install,set_light
from ghost_brow_patch import mount_correction
from cinema2 import CinemaFrame
import living_extras as L
mount(P);install(P,preset='terrace');mount_correction(P)
W,H,FPS=1280,720,24
SP={'أمين':'amin','سي حسن':'hassan','سي الطاهر':'taher','حمزة':'hamza','سعاد':'souad'}
class C:pass
C.P=P

def s(x):x=max(0,min(1,x));return x*x*(3-2*x)
def e(t,a,b):return s((t-a)/max(.0001,b-a))
def mix(a,b,u):return a+(b-a)*u
def pulse(t,a,b,c):return e(t,a,b)*(1-e(t,b,c))
def anchor(n,x,g,h,side,flip=False):
 at=P.R.attach(n);nx=P.R.MAN['characters'][n]['front']['neck'][0];gl=P.R.ground_local(n);q=h/gl;p=at['ankle_'+side];return(x+(-1 if flip else 1)*(p[0]-nx)*q,g+(p[1]-gl)*q)
C.anchor=anchor

from action_library import finite_walk,gait_pose,gait_receipt,TRACE

def walk(n,x0,x1,g,h,t,a,b,flip=False,cycle=.95):return finite_walk(anchor,n,x0,x1,g,h,t,a,b,flip,cycle)

def camera(frame,cx,cy,z):
 ww=W/(2*z);hh=H/(2*z);cx=max(ww,min(W-ww,cx));cy=max(hh,min(H-hh,cy));return frame.crop((round(cx-ww),round(cy-hh),round(cx+ww),round(cy+hh))).resize((W,H),Image.Resampling.LANCZOS).convert('RGB')

class Timeline:
 def __init__(self,sc):
  self.j=json.load(open(OUT/f'S{sc:02}-timeline.json'));self.fs=self.j['frames'];self.cues=self.j['cues'];self.actions=self.j['actions'];self.by={c['id']:c for c in self.cues};sr,a=wavfile.read(OUT/f'S{sc:02}-dry.wav');assert sr==48000 and len(a)==self.fs*2000
  a=a[:,0].astype(np.float32)/32768.;self.rms=np.sqrt(np.mean(a.reshape((-1,2000))**2,axis=1));self.mx=max(.025,np.percentile(self.rms[self.rms>.005],90))
 def cue(self,f):return next((q for q in self.cues if q['start_f']<=f<q['end_f']),None)
 def preceding(self,f):return next((q for q in self.cues[::-1] if q['start_f']<=f),self.cues[0])
 def action(self,f):return next((q for q in self.actions if q['start_f']<=f<q['end_f']),None)
 def a(self,id):return self.by[id]['start_f']/24
 def b(self,id):return self.by[id]['end_f']/24
 def q(self,id,t):return pulse(t,self.a(id),self.a(id)+.45,self.b(id)+.22)
 def mouth(self,n,f):
  q=self.cue(f)
  if not q or SP.get(q['speaker'],q['speaker'])!=n:return 0.
  u=min(1,(f-q['start_f']+1)/2,(q['end_f']-f)/2);return min(1,max(0,(self.rms[f]/self.mx-.035)*.82))*u

def blink(n,t):return max(0,1-abs(((t+{'amin':.6,'hassan':2.3,'taher':1.4,'hamza':.9,'souad':.2}.get(n,0))%4.7)-.1)/.12)
def pose(T,n,f,expr='neutral',gaze=(0,0),head=0,lean=0,shift=0,squat=0,hands=None,grips=None,wrist=None,kinds=None,feet=None,knees=None):
 return Pose(expr=expr,gaze=gaze,head=head,lean=lean,shift=shift,squat=squat,mouth=T.mouth(n,f),blink=blink(n,f/24),hands=hands or {},grips=grips or {},wrist=wrist or {},kinds=kinds or {},feet=feet or {},knees=knees or {})

@functools.lru_cache(32)
def pack_tile(h):
 p=photo(ROOT/'carry.png')
 return p.resize((round(.186*h),round(.24*h)),Image.Resampling.LANCZOS)
def actor(frame,cin,n,x,g,h,p,flip=False,shadow=True):
 p=gait_pose(p,p.feet,n,x,g,h,flip,anchor)
 # Finite depth: project pelvis down only as far as required for the
 # planted and swinging ankles. Leave the foot coordinates untouched.
 if getattr(p.feet,'active',False) and p.feet.start[1]!=p.feet.end[1]:
  v=P.R.attach(n); sc=h/P.R.ground_local(n);sg=-1 if flip else 1
  for side in ('left','right'):
   mid=np.array(v['knee_'+side]);hp=np.array(v['hip_'+side]);ank=np.array(v['ankle_'+side])
   limit=(np.linalg.norm(hp-mid)+np.linalg.norm(mid-ank))*sc*.998
   tx,ty=p.feet[side]
   hx=x+sg*sc*(hp[0]-P.R.MAN['characters'][n]['front']['neck'][0])+p.shift*h
   hy=g+sc*(hp[1]-P.R.ground_local(n))
   p.squat=max(p.squat,(ty-hy-math.sqrt(max(0,limit**2-(tx-hx)**2))+.45)/h)
  p.hip_roll=0.
 im=Image.new('RGBA',(W,H));r=P.draw_actor(im,n,x,g,h,p,flip);gait_receipt(n,p,r);bb=im.getbbox()
 if n=='amin':
  d=1 if flip else -1
  sx,sy=r['shoulders']['left']; layer=Image.new('RGBA',im.size)
  z=pack_tile(round(h));px=sx+d*.037*h;py=sy-h*.035
  layer.alpha_composite(z,(round(px-z.width*.5),round(py)));layer.alpha_composite(im);im=layer
  # One visible shoulder strap follows the shoulder and the waist.
  v=ImageDraw.Draw(im)
  points=[(sx+d*h*.04,sy),(sx-d*h*.038,sy-.012*h),(sx-d*h*.066,sy+.079*h),(sx-d*h*.051,sy+.128*h),(sx+d*h*.016,sy+.148*h)]
  v.line(points,fill=(28,44,43),width=max(2,round(h*.02)),joint='curve')
  v.line(points,fill=(98,117,100),width=max(1,round(h*.006)),joint='curve');bb=im.getbbox()
 if bb:cin.actor(frame,im.crop(bb),(bb[0],bb[1]),feet=[(v[0],v[1]+h*.014) for v in r['ankles'].values()] if shadow else [],shadow=.85 if shadow else 0,wrap=.31)
 return r

def phone(frame,center,size=47,tilt=0,display=None):
 w=round(size*.62);h=size;im=Image.new('RGBA',(w+6,h+6));d=ImageDraw.Draw(im);d.rounded_rectangle((2,2,w+3,h+3),radius=5,fill=(36,30,29),outline=(155,112,73),width=1);d.rounded_rectangle((5,5,w,h),radius=2,fill=(26,52,57));
 if display:d.text((w/2+2,h/2),display,font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',max(6,int(size*.15))),anchor='mm',fill=(219,229,194))
 im=im.rotate(tilt,Image.Resampling.BICUBIC,expand=True);frame.alpha_composite(im,(round(center[0]-im.width/2),round(center[1]-im.height/2)))

@functools.lru_cache(maxsize=64)
def photo(path):return Image.open(path).convert('RGBA')

def make_cinema(filename,preset='street',light=(-.7,-1)):
 return CinemaFrame(Image.open(ART/filename).convert('RGB').resize((W,H),Image.Resampling.LANCZOS),preset=preset,light=light,grain=.20)
