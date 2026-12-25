# EPISODE EXAMPLE (Free Delivery), not a generic engine -- see docs/FREE-DELIVERY-INTEGRATION.md
# Imported 2026-12-25 from Free Delivery canonical snapshot (619-entry final-source.zip,
# sha256 459beed5...), path/config adaptations only; see docs/FREE-DELIVERY-INTEGRATION.md.
#!/usr/bin/env python3
"""Free Delivery recovery cut. Native 184s, 4416 frames, silent Darija captions.
Built on immutable Phase 2 source. No external service; explicit camera/actor contacts."""
from __future__ import annotations
import argparse,math,os,time,json,subprocess,sys
from pathlib import Path
from functools import lru_cache
from collections import OrderedDict
from dataclasses import dataclass
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps
from director2 import Film as Parent,smooth,e,p,mix
import performance as P
from performance import Pose
from character_faces import mount
from character_look import install,set_light
from cinema2 import CinemaFrame
from props2 import draw_contact_shadow
from p3_props import draw3,anchors3
from p3_acting import carry_pair, composite_block, StairGround, prestage_load, walk_block, seated_block
import config as _config
ROOT=_config.assets_root() or Path(__file__).resolve().parents[1];ART=_config.art_dir();FPS=24;DUR=184;N=4416
FONT=str(ART/'fonts'/'NotoSansArabic-Bold.ttf') if (ART/'fonts'/'NotoSansArabic-Bold.ttf').is_file() else '/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf'
def ease(t,a,b):return smooth((t-a)/max(.001,b-a))
def chain(t,arr):
 if t<=arr[0][0]:return arr[0][1]
 for (a,x),(b,y) in zip(arr,arr[1:]):
  if t<=b:return mix(x,y,ease(t,a,b))
 return arr[-1][1]
def load_story():
 j=json.loads((Path(__file__).resolve().parent/'story3.example.json' if not (ROOT/'source'/'story3.json').is_file() else ROOT/'source'/'story3.json').read_text());cs=j.get('cues',j.get('captions',[]));return [(c.get('in_frame',c.get('start_frame',round(c.get('start_s',0)*24)))/24,c.get('out_frame',c.get('end_frame',round(c.get('end_s',0)*24)))/24,c['speaker'].lower(),c.get('text',c.get('darija',''))) for c in cs]
@dataclass
class Beat:
 scene:str;cx:float;gy:float;angle:float=0.;yaw:float=0.;lift:float=0.;effort:float=0.;travel:float=0.;carry:bool=False;cushion:bool=True;dolly:bool=False;seated:bool=False;rev:bool=False
class Film(Parent):
 def __init__(self,V=False):
  self.V=V;self.W,self.H=(1080,1920) if V else (1920,1080);self.size=(self.W,self.H);self.caches=OrderedDict();self.light=None;self.plates={};self.paths={};self.stair_meta={};self.cues=load_story();self.contacts=[];mount(P);install(P,'terrace')
  for scene in ['street','alley','stair','stair_mid','landing','cafe']:
   suff='V' if V else 'H'; names=[f'p3_{scene}_{suff}.jpg',f'p3_{scene}_{suff}.png'] if scene!='cafe' else ['cafe_portrait.png' if V else 'cafe_wide.png'];pa=next((ART/n for n in names if (ART/n).is_file()),None)
   if pa is None:continue
   im=Image.open(pa).convert('RGBA');assert im.size==self.size,(pa,im.size);self.paths[scene]=pa;self.plates[scene]=CinemaFrame(im,preset='street' if scene in ('street','alley') else 'cafe',light=(.65,-1) if scene in ('street','alley') else (-.65,-1))
  a=ART/'p3_stair_anchors.json'
  if a.is_file():self.stair_meta=json.loads(a.read_text())
  self.HA=(.235 if V else .48)*self.H;self.SW=(.53 if V else .43)*self.W
 def caption3(self,f,t):
  q=next((x for x in self.cues if x[0]<=t<x[1]),None)
  if not q:return
  W,H=f.size;d=ImageDraw.Draw(f);fn=ImageFont.truetype(FONT,40 if self.V else 43);w=d.textlength(q[3],font=fn,direction='rtl',language='ar');y=H-(132 if self.V else 90)
  if w>W*.88:fn=ImageFont.truetype(FONT,int(fn.size*W*.88/w));w=d.textlength(q[3],font=fn,direction='rtl',language='ar')
  d.rounded_rectangle((W/2-w/2-20,y-8,W/2+w/2+20,y+54),radius=15,fill=(17,23,26,235));d.text((W/2,y+1),q[3],font=fn,direction='rtl',language='ar',anchor='mt',fill=(255,244,216))
 def q(self,t):return next((x for x in self.cues if x[0]<=t<x[1]),None)
 def start3(self,s):
  if s not in self.plates:raise FileNotFoundError('native camera missing: '+s)
  pr='terrace' if s in ('street','alley') else 'cafe' if s=='cafe' else 'window'
  if self.light!=pr:set_light(P,pr);self.light=pr;self.caches.clear()
  c=self.plates[s];return c.start(),c
 def beat(self,t):
  W=self.W
  if t<32:return Beat('street',.46,.84)
  if t<40:
   x=chain(t,[(32,.46),(35,.46),(37,.47),(40,.63)]);return Beat('street',x,.84,8*p(t,33,34.1,35.6)-7*p(t,37,38,40),0,ease(t,32,35),.7,(x-.46)*W,True)
  if t<48:
   x=chain(t,[(40,.37),(44,.40),(48,.47)]);y=chain(t,[(40,.85),(44,.82),(48,.775)]);return Beat('alley',x,y,0,0,.80,.76,(x-.37)*W,True)
  if t<70:
   x=chain(t,[(48,.47),(51,.43),(54,.47),(57,.43),(61,.49),(64,.46),(68,.44),(70,.48)]);yaw=chain(t,[(48,5),(51,42),(54,-28),(57,11),(61,52),(64,-30),(68,42),(70,15)]);angle=chain(t,[(48,0),(51,8),(54,-12),(57,8),(61,-7),(64,6),(68,0),(70,0)]);swap=56.5<=t<59.2;return Beat('alley',x,.775,0 if swap else angle,0 if swap else yaw,0 if swap else .64*(1-p(t,56.35,56.65,59.5)),.95,(x-.47)*W,not swap)
  if t<86:
   x=chain(t,[(70,.48),(73,.48),(76,.49),(79,.49),(82,.493),(86,.49)]);y=chain(t,[(70,.775),(78,.775),(82,.714),(86,.665)]);yaw=chain(t,[(70,15),(74,5),(77,56),(79,80),(82,86),(86,86)]);return Beat('alley',x,y,0,yaw,.55+.34*ease(t,76,79),.72,(x-.48)*W,True,t<75)
  if t<106:
   x=chain(t,[(86,.175),(89,.205),(92,.245),(95,.29),(97,.28),(101,.36),(104,.408),(106,.426)]);return Beat('stair',x,.80,-12.5,0,.87,.95,(x-.175)*W,True,False)
  if t<118 and not self.V:
   z=ease(t,106,108.1);return Beat('stair_mid',.511,.815,0,0,.70*(1-z),.32,0,t<108.1,False,False,t>=108.1)
  if t<122:
   u=ease(t,118,119.4);x=chain(t,[(118,.426),(119,.46),(122,.69)]);return Beat('stair',x,.80,-12*u,0,u*.84,.75,(x-.175)*W,True,False)
  if t<139:
   x=chain(t,[(122,.48),(125,.58),(128,.58)]);return Beat('landing',x,.85,0,0,1-ease(t,125.4,128),.54,(x-.48)*W,t<128,False)
  if t<145:
   x=chain(t,[(139,.69),(142,.43),(145,.22)]);return Beat('stair',x,.80,-8,2,.85,.76,(x-.69)*W,True,False,False,False,True)
  if t<152:
   x=chain(t,[(145,.49),(146,.49),(148,.40),(150,.32),(152,.22)]);y=chain(t,[(145,.665),(146.5,.714),(148,.78),(152,.846)]);yaw=chain(t,[(145,85),(146.5,78),(148,40),(150,12),(152,0)]);return Beat('alley',x,y,0,yaw,.82,.76,(x-.49)*W,True,False,False,False,True)
  if t<168:
   x=chain(t,[(152,.46),(160,.46),(164,.52),(168,.68)]);low=1-ease(t,152,154);load=p(t,160,161,162.4);return Beat('street',x,.84,0,0,max(low,.65*load),.45 if low or load else 0,(x-.46)*W,t<154 or 160<=t<162.4,False,t>=160.5)
  if t<178:
   x=chain(t,[(168,.24),(173,.45),(176,.55),(178,.55)]);un=p(t,174.6,175.1,176.5);return Beat('cafe',x,.855,0,0,.65*un,.38 if un else 0,(x-.24)*W,174.6<=t<176.5,t>=176.3,t<176.5)
  return Beat('cafe',.55,.855,seated=t>=179.1)
 def gp(self,b):
  if b.scene not in ('stair','stair_mid','landing'):return lambda x:b.gy*self.H
  k=b.scene+('_V' if self.V else '_H')
  if k in self.stair_meta:
   try:return StairGround.from_camera(self.stair_meta[k],self.W,self.H)
   except Exception as ex:raise ValueError('Invalid stair camera support contract') from ex
  raise FileNotFoundError('stair anchors required')
 def pose3(self,n,t,expr,gaze,grips=None):
  off={'amin':.25,'hassan':1.1,'souad':2.25,'taher':.64}[n]; blink=max(0,1-abs((t+off)%4.67-2.03)/.12);q=self.q(t);mouth=0
  if q and q[2]==n and expr not in ('happy','shocked','angry'):mouth=.55*abs(math.sin(t*7))*p(t,q[0],min(q[0]+.2,q[1]-.1),q[1])
  return Pose(expr=expr,gaze=gaze,blink=blink,head=2*math.sin(t*1.7+off),turn=gaze[0]*.5,lean=2*math.sin(t*1.2+off),shift=.005*math.sin(t),mouth=mouth,grips=grips or {},kinds={k:'grip' for k in grips or {}})
 def stand(self,f,c,n,x,y,h,t,expr,gaze,grips=None):
  return self.act(f,c,n,(x,y,h),self.pose3(n,t,expr,gaze,grips),False)
 def height(self,b,sw):return .247*self.H if b.scene=='stair' else .44*self.H if b.scene=='stair_mid' else .37*self.H if b.scene=='landing' else min(self.HA,sw/1.50) if b.scene=='alley' else self.HA
 def extras(self,f,c,b,t,base,sw,h,gp,ag,carry):
  W,H=self.size
  # Rear observers and story objects. No duplicate loose cushion after it leaves sofa.
  if b.scene in ('street','cafe'):
   x=(.88 if b.cx<.52 else .12)*W;y=(b.gy-.018)*H
   if not b.dolly:self.stand(f,c,'souad',x,y,h*.85,t,'deadpan',(.65 if x<base[0] else -.65,.2))
  tx=max(.11*W,min(.89*W,base[0]-(.21 if b.scene=='stair' else .34)*W));ty=gp(tx) if b.scene=='stair' else b.gy*H-.008*H;th=h*.82
  if b.scene=='alley' and not (82<=t<86 or 145<=t<146.5):ty=max(ty,.83*H)
  if b.scene=='stair_mid':tx=.77*W;ty=gp(tx)
  if b.scene=='landing':tx=.86*W;ty=gp(tx)
  if 70<=t<77:tx=base[0]-mix(.34,.20,p(t,70,73.5,77))*W;ty=max(ty,.83*H)
  held=None;grips={}
  if nreceipt(t):
   # early and later physical receipt, illustrated close shots give legible order.
   x=(.28 if t<32 else .85)*W;tx=x;ty=gp(tx) if t>=128 else (b.gy-.012)*H;rw=th*.34;rb=(x+.17*th,ty-.33*th);ra=anchors3('receipt',rb,rw,folded=t<128);target=ra.get('grip_left',ra.get('grip',rb));grips={'right':target};held=('receipt',rb,rw,target,{'folded':t<128})
  elif not b.cushion and 75<=t<176.3:
   basec=(tx+.12*th,ty-.29*th);cw=th*.40;ca=anchors3('cushion',basec,cw);target=ca.get('grip_left',ca.get('grip',basec));grips={'right':target};held=('cushion',basec,cw,target,{})
  elif 73.5<=t<75 and 'cushion_grip' in ag:grips={'right':ag['cushion_grip']}
  out=self.stand(f,c,'taher',tx,ty,th,t,'tracking',(.6,.1),grips)
  if held:
   k,obj,w,targ,kw=held;a=out['grips']['right'];ob=(obj[0]+a[0]-targ[0],obj[1]+a[1]-targ[1]);draw3(f,k,ob,w,**kw);out['restamp']('right')
 def render(self,t):
  ins=self.insert(t)
  if ins is not None:self.caption3(ins,t);return ins.convert('RGB')
  W,H=self.size;b=self.beat(t);b.yaw=round(b.yaw/2)*2;f,c=self.start3(b.scene);gp=self.gp(b)
  cx=(.48+(b.cx-.48)*.58 if self.V else b.cx)*W;sw=.30*H if b.scene=='stair' else .30*W if b.scene=='stair_mid' else .34*W if b.scene=='landing' else self.SW
  if b.scene=='alley':sw*=max(.52,min(1.,.60+(b.gy-.71)*2.8))
  h=self.height(b,sw);gr=gp.body_y(cx) if hasattr(gp,'body_y') else gp(cx)
  if b.scene in ('stair','landing') and hasattr(gp,'body_y'):
   span=sw*.44+h*.28;b.angle=math.degrees(math.atan2(gp.body_y(cx+span)-gp.body_y(cx-span),2*span))+4*math.sin(t*2.1)*p(t,94.6,96,102)
  base=(cx,gr-b.lift*.13*h)
  if b.dolly:
   dw=sw*.98;un=ease(t,174.7,176.3) if b.scene=='cafe' else 0;ld=ease(t,160.5,162.2) if b.scene=='street' else 1;db=(cx-sw*.85*un+sw*.52*(1-ld),gr);da=anchors3('dolly',db,dw);base=(cx,mix(gr,da['deck'][1],ld)*(1-un)+gr*un);draw_contact_shadow(f,db,dw*.85,opacity=.49);draw3(f,'dolly',db,dw)
  else:draw_contact_shadow(f,(cx,gr),sw*.84,opacity=.25 if b.lift>.1 else .53)
  names=('hassan','amin') if t<56.5 else ('amin','hassan')
  if b.carry:
   base,b.angle,ag=prestage_load(base,sw,b.angle,b.yaw,gp,h,lift=b.lift,names=names,cushion_visible=b.cushion)
  else:ag=anchors3('sofa',base,sw,angle=b.angle,yaw=b.yaw,cushion_visible=b.cushion)
  self.extras(f,c,b,t,base,sw,h,gp,ag,b.carry)
  def sofa():return draw3(f,'sofa',base,sw,angle=b.angle,yaw=b.yaw,cushion_visible=b.cushion)
  if b.carry:
   blocks=carry_pair((ag['grip_left'],ag['grip_right']),gp,h,t,travel=b.travel,direction=-1 if b.rev else 1,lift=b.lift,effort=b.effort,setback=.8*p(t,50,52,54),glance=.30+.24*math.sin(t*.8),names=names,walk=.85 if abs(b.travel)>3 else 0.)
   rr=[]
   for block in blocks:
    q=self.q(t)
    if q and q[2]==block.name:block.pose.mouth=.60*abs(math.sin((t-q[0])*8))*p(t,q[0],min(q[0]+.15,q[1]-.05),q[1])
    z=composite_block(f,c,block);err=math.dist(z['grips'][block.hand],block.target);rr.append((block,z,err))
   sofa()
   if abs(b.yaw)>8:rr[1 if b.yaw>0 else 0][1]['foreground']()
   for a,z,er in rr:z['restamp'](a.hand)
   if int(round(t*24))%12==0:self.contacts.append({'t':round(t,3),'scene':b.scene,'grip_px':[round(z[2],5) for z in rr]})
  else:
   swap=56.5<=t<59.2
   if swap:sofa()
   for i,n in enumerate(names):
    if n=='hassan' and b.seated:continue
    xx=max(.09*W,min(.91*W,cx+(-1 if i==0 else 1)*(sw*.49+h*.245)));yy=gp(xx)
    if b.scene=='stair_mid':xx=(.28 if n=='amin' else .69)*W;yy=gp(xx)
    if swap:
     u=ease(t,56.5,59.2);xx=mix(.23 if n=='hassan' else .76,.76 if n=='hassan' else .23,u)*W;yy=max(.84*H,b.gy*H)+(-1 if n=='amin' else 1)*.034*H*math.sin(math.pi*u)
    expr='happy' if t<32 else 'wince' if 106<=t<122 else 'sheepish' if 152<=t else 'deadpan';ga=(.65 if xx<cx else -.65,.15)
    if b.dolly or swap:
     a=walk_block(n,xx,yy,h,t,travel=b.travel if b.dolly else (xx-.23*W),direction=1,walk=.7,expr=expr);composite_block(f,c,a)
    else:self.stand(f,c,n,xx,yy,h,t,expr,ga)
   if not swap:sofa()
   if b.dolly and t<174.6:
    a=carry_pair((ag['grip_left'],ag['grip_right']),gp,h*.85,t,travel=b.travel,lift=.65,effort=.04,names=('amin','souad'),glance=.4,walk=.8)[1];z=composite_block(f,c,a);z['restamp'](a.hand)
   if b.seated:
    seat=ag['seat'];q=ease(t,108.1,109.3) if t<122 else ease(t,179.0,179.9);a=seated_block('hassan',(seat[0]+sw*.10,seat[1]+.04465*sw),h,t,settle=q,glance=ease(t,110,111.5) if t<122 else ease(t,180,181));composite_block(f,c,a,shadow=0)
  # Actual near-wall aperture only after crossing the threshold, never on approach.
  if b.scene=='alley' and (82<=t<86 or 145<=t<146.5):
   m=ART/f'p3_alley_{"V" if self.V else "H"}_aperture.png'
   if m.is_file():f=Image.composite(f,c.start(),self.mask(m))
  if b.scene=='street' and t<32:
   db=(chain(t,[(0,.65),(7.8,.65),(10,.83),(15.6,.83),(19.4,.75),(31,.83)])*W,H*.86);draw3(f,'dolly',db,sw*.42)
  if b.scene=='street' and 153.3<=t<160.5:
   x=chain(t,[(153.3,.83),(158,.74),(160.5,.67)])*W;draw3(f,'dolly',(x,gr),sw*.55)
  if not self.V:
   z,cx2,cy=1.,.5,.5
   if t<2.2:z,cx2,cy=1.55,.43,.64
   elif 8<=t<16:z,cx2,cy=1.12,.48,.57
   elif 26<=t<32:z,cx2,cy=1.17,.48,.57
   elif 48<=t<56:z,cx2,cy=1.10,b.cx,.59
   elif 70<=t<76:z,cx2,cy=1.15,b.cx,.60
   elif 91<=t<95:z,cx2,cy=1.36,b.cx,.66
   elif 106<=t<117:z,cx2,cy=1.06,.51,.62
   elif 124<=t<132:z,cx2,cy=1.10,.50,.60
   elif 155<=t<160:z,cx2,cy=1.12,.64,.57
   elif t>=179:z,cx2,cy=1.12,.55,.58
   if z>1:
    cx2=max(.5/z,min(1-.5/z,cx2));cy=max(.5/z,min(1-.5/z,cy));f=f.crop(tuple(round(x) for x in ((cx2-.5/z)*W,(cy-.5/z)*H,(cx2+.5/z)*W,(cy+.5/z)*H))).resize((W,H),Image.Resampling.LANCZOS)
  self.caption3(f,t);return f.convert('RGB')
 @lru_cache(5)
 def mask(self,path):return Image.open(path).convert('L')
 def insert(self,t):
  if self.V:return None
  for begin,end,kind in [(21,24,'folded'),(64,68,'strain'),(134,138,'receipt')]:
   if begin<=t<end:
    p=ART/f'p3_insert_{kind}_H'/f'{int(round((t-begin)*24))+1:03d}.png'
    if p.is_file():
     im=Image.open(p).convert('RGBA')
     return ImageOps.mirror(im) if kind=='strain' else im
    # With a missing illustrated insert the diegetic prop path still runs; final
    # qualification explicitly records whether inserts were included in the cut.
  return None

def nreceipt(t):return 16<=t<32 or 128<=t<139

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--vertical',action='store_true');ap.add_argument('--frame',type=int);ap.add_argument('--start',type=int,default=0);ap.add_argument('--end',type=int,default=N);ap.add_argument('--out',required=True);a=ap.parse_args();o=Path(a.out);o.parent.mkdir(parents=True,exist_ok=True);f=Film(a.vertical);s=time.perf_counter()
 if a.frame is not None:f.render(a.frame/24).save(o);return
 W,H=f.size;cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','21','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart','-colorspace','bt709',str(o)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 try:
  for i in range(a.start,a.end):
   proc.stdin.write(f.render(i/24).tobytes())
   if (i-a.start)%96==0:print(i,'/',a.end,'elapsed',round(time.perf_counter()-s,2),flush=True)
 finally:proc.stdin.close()
 if proc.wait():raise RuntimeError('ffmpeg failed')
 o.with_suffix('.contacts.json').write_text(json.dumps(f.contacts,indent=2));print(json.dumps({'frames':a.end-a.start,'size':f.size,'elapsed':time.perf_counter()-s,'file':str(o)}),flush=True)
if __name__=='__main__':main()
