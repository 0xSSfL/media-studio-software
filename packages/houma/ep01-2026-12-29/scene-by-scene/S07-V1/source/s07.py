"""Houma S07 – the invitation; recovered existing evening scene, 1320f.
Keep exact D086–D096. New staging restores owner-approved wardrobe, actual
quiet courtyard/road edge, profile walk and supported bicycle contact."""
from day_common import *
from directed_walk import amin_profile
from plate_repairs import street_cinema,street_vendor
from PIL import ImageEnhance,ImageChops
from functools import lru_cache

T=Timeline(7);set_light(P,'amber')
street=street_cinema()
raw_alley=Image.open(ART/'ALLEY.png').convert('RGBA');raw_alley=raw_alley.resize((round(raw_alley.width*720/raw_alley.height),720),Image.Resampling.LANCZOS).crop((0,0,W,H))
alley=CinemaFrame(raw_alley.convert('RGB'),preset='cafe',light=(.7,-1),grain=.20)
STEEL=Image.open(ROOT/'bike-steel.png').convert('RGBA')
BX,BG,BS=510,568,.53
# Exact historical red cycle, same steel SHA as approved S02 V4.
def settle(frame):
 im=frame.convert('RGB');im=ImageEnhance.Brightness(im).enhance(.94);r,g,b=im.split();return Image.merge('RGB',(r.point(lambda v:min(255,round(v*1.035))),g,b.point(lambda v:round(v*.94))))
def pulse01(f,a,b,c,d):return e(f,a,b)*(1-e(f,c,d))
def blinkat(f,*ts):return max(0,max(1-abs(f-t)/3 for t in ts))
def speaking(n,f):return T.mouth(n,f)
def talk(n,f,x,g,h,direction,kind='tracking',amp=.6,gaze=None):
 q=T.cue(f);u=0
 if q and SP.get(q['speaker'])==n:
  z=(f-q['start_f'])/max(1,q['end_f']-q['start_f']);u=amp*math.sin(math.pi*max(0,min(1,z)))**1.4
 p=pose(T,n,f,kind,gaze=gaze or (direction*.71,.04),head=direction*(1.8+3*u),lean=direction*1.5*u,squat=.006*u)
 p.turn=direction*.56;p.hands={};p.kinds={}
 return p,u

# Native 2x detail and stable camera; distinct meaningful state changes.
def street_scene(f):
 im=stage(street)
 # No duplicate baked bicycle or wandering clone. Existing shop and vendor
 # remain from approved S02; Hassan is on his normal doorstep.
 hx,hg,hh=149,597,338;ax,ag,ah=420,650,418
 id=T.preceding(f)['id']
 hp,u=talk('hassan',f,hx,hg,hh,1,'sheepish' if f<111 else 'tracking')
 hp.blink=blinkat(f,33,98,159,280,394,484,546)
 if f<48:
  # A restrained welcoming look follows Amin as the worker returns.
  hp.gaze=(.9,.08);hp.head=3
 if id=='D086':hp.hands['right']=(hx+65+u*26,hg-111-u*38);hp.kinds['right']='open'
 if id=='D088':hp.hands['right']=(hx+62+u*35,hg-114-u*24);hp.kinds['right']='open'
 if id=='D090':
  v=pulse01(f,433,451,482,510)
  hp.gaze=(.95,.12-.25*v);hp.hands['right']=(hx+70+54*v,hg-111-65*v);hp.kinds['right']='open';hp.head=5*v
 actor(im,street,'hassan',hx,hg,hh,hp)
 ap,u=talk('amin',f,ax,ag,ah,-1,'sheepish' if id=='D087' else 'tracking',gaze=(-.9,.03))
 ap.blink=blinkat(f,18,92,168,256,348,419,490,540)
 # Time cut from S06 implies return to neighborhood. Already nearby, not
 # a forced long traversal compressed to the first greeting.
 if f<48:
  ar=amin_profile(im,street,ap,[(0,548,650,418),(23,489,650,418),(48,420,650,418)],[0,12,24,36,48,60],f,-1,1.)
 elif f>=511:
  ar=amin_profile(im,street,ap,[(511,420,650,418),(532,476,650,418),(552,521,650,418)],[511,521,531,541,552,565],f,1,e(f,511,526))
 else:
  if id=='D087':ap.hands['right']=(ax+55-20*u,ag-128-37*u);ap.kinds['right']='open'
  if id=='D089':ap.hands['right']=(ax+48-48*u,ag-143-38*u);ap.kinds['right']='open'
  if id=='D090':ap.gaze=(mix(-.88,.76,e(f,458,490)),.03);ap.head=3*e(f,458,490)
  rr=actor(im,street,'amin',ax,ag,ah,ap,bag_on=True);ar={'root':[ax,ag,ah],'ankles':rr['ankles']}
 # Use measured open two-shot. No heads cropped; closer reaction is optional
 # but retains both speaking people and the physical doorstep.
 if 48<=f<511:
  x,y,z=(340,367,1.18) if id in ('D086','D087','D089') else (365,365,1.15)
 else:x,y,z=640,352,1.0
 return settle(camera(im,x,y,z)),{'shot':'Hassan doorstep / purposeful neighborhood walk','cue':id,'bag':'shoulder','amin':ar,'hassan_root':[hx,hg,hh]}

@lru_cache(40)
def bike_tile(theta,lean):
 # Historical wheel, frame and red saddle geometry; preserve wheel contact
 # at exact road y558. Lateral wobble is a modest projection shear about
 # the tire-ground line, not floating wheels or an arbitrary bike jump.
 sc=2;w,h=STEEL.size
 lay=Image.new('RGBA',(w,h));d=ImageDraw.Draw(lay)
 for x,y,rx,ry in [(160,430,98,102),(540,430,99,102)]:
  for k in range(28):
   a=k*math.tau/28;d.line((x,y,x+rx*math.cos(a),y+ry*math.sin(a)),fill=(143,124,103,220) if k%3==0 else (90,79,71,190),width=1)
 C=np.array([312.,454.]);CF=np.array([338.,440.]);v=np.array([62*math.cos(theta),55.18*math.sin(theta)]);pn=C+v;pf=CF-v
 d.line((*CF,*pf),fill=(119,108,93,255),width=7);d.rounded_rectangle((pf[0]-16,pf[1]-2,pf[0]+16,pf[1]+7),radius=2,fill=(55,48,45,255))
 lay.alpha_composite(STEEL);d=ImageDraw.Draw(lay)
 d.line((*C,*pn),fill=(71,62,55,255),width=10);d.line((* (C+[0,-2]),*(pn+[0,-2])),fill=(180,164,138,255),width=5)
 d.ellipse((C[0]-8,C[1]-8,C[0]+8,C[1]+8),fill=(101,90,75,255))
 d.rounded_rectangle((pn[0]-18,pn[1]-2,pn[0]+18,pn[1]+6),radius=2,fill=(52,45,41,255))
 pad=40;tile=Image.new('RGBA',(w+2*pad,h));tile.alpha_composite(lay,(pad,0));tile=tile.transform(tile.size,Image.Transform.AFFINE,(1,-lean,lean*546,0,1,0),Image.Resampling.BICUBIC)
 return tile.resize((round(tile.width*BS*sc),round(tile.height*BS*sc)),Image.Resampling.LANCZOS),pn
def cycle(frame,theta,lean):
 tile,pn=bike_tile(round(theta,4),round(lean,4));sc=factor(frame)
 assert sc==2
 tr=lambda p:(BX+BS*(p[0]+lean*(p[1]-546)),BG+BS*(p[1]-546))
 # Keep the two tires and soft contact shadows on the road, ahead of curb.
 d=ImageDraw.Draw(frame)
 for x in (160,540):
  X,Y=tr((x,546));d.ellipse(rect((X-15,Y-2,X+15,Y+4),sc),fill=(58,40,48,130))
 frame.alpha_composite(tile,(round((BX-40*BS)*sc),round((BG-546*BS)*sc)))
 return {'rack':tr((94,298)),'grip':tr((406,207)),'seat':tr((245,274)),'pedal':tr(pn),'rear':tr((160,546)),'front':tr((540,546))}
def invitation(f):
 im=stage(alley);id=T.preceding(f)['id'];tx,tg,th=706,590,378;ax,ag,ah=474,594,392
 # Taher is already waiting with this one actual bicycle in the quiet
 # courtyard beside his door. He visibly supports it, no duplicate elsewhere.
 # Small meaningful private glance; then pedal attempt between approved lines.
 attempt=pulse01(f,974,997,1013,1048)
 wobble=.024*math.sin((f-974)*.22)*attempt+ .014*pulse01(f,1222,1236,1250,1268)
 theta=math.radians(73-8*attempt)
 b=cycle(im,theta,wobble)
 tp,u=talk('taher',f,tx,tg,th,-1,'sheepish' if id in ('D092','D094','D096') else 'tracking')
 tp.blink=blinkat(f,575,653,714,829,948,986,1035,1083,1158,1229,1286)
 # Coherent hands on bicycle; near hand owns handle throughout.
 tp.grips={'left':b['grip']};tp.kinds={'left':'grip'};tp.wrist={'left':0};tp.elbows={'left':(.12,1.),'right':(-.6,.8)}
 if id=='D092':
  tp.hands['right']=(tx-62-28*u,tg-102-22*u);tp.kinds['right']='open'
 if id=='D094':
  tp.hands['right']=(tx-62-17*u,tg-102-22*u);tp.kinds['right']='open'
 lookR=pulse01(f,961,973,980,990);lookL=pulse01(f,973,987,991,997)
 tp.gaze=(mix(-.72,.88,lookR),.06+.77*attempt);tp.gaze=(mix(tp.gaze[0],-.98,lookL),tp.gaze[1]);tp.head+=3*lookR-4*lookL+4*attempt
 if attempt:
  # Foot lift to the actual nearby pedal; opposite foot planted; actual
  # frame and point registered. No leg goes inside either tire silhouette.
  a=anchor('taher',tx,tg,th,'right',True)
  tp.feet={'right':(mix(a[0],b['pedal'][0],attempt),mix(a[1],b['pedal'][1]-5,attempt)-7*math.sin(math.pi*attempt)),
           'left':anchor('taher',tx,tg,th,'left',True)}
  tp.knees={'right':(-.62,.28),'left':(.3,.8)};tp.lean=-2.6*attempt;tp.squat=.008*attempt
 tr=actor(im,alley,'taher',tx,tg,th,tp,True)
 tr['restamp'](im,'left')
 ap,u=talk('amin',f,ax,ag,ah,1,'tracking' if id not in ('D091','D095') else 'sheepish',gaze=(.86,.06+.48*attempt))
 ap.blink=blinkat(f,569,645,727,805,865,930,980,1051,1120,1188,1248,1302)
 if f<599:
  aa=amin_profile(im,alley,ap,[(552,356,594,392),(576,414,594,392),(599,474,594,392)],[552,564,576,588,599,611],f,1,1.)
 else:
  hold=e(f,834,872)
  if hold:
   start=(ax+61,ag-116);dst=b['rack'];target=(mix(start[0],dst[0],hold),mix(start[1],dst[1],hold))
   ap.grips={'right':target};ap.wrist={'right':-85};ap.kinds={'right':'grip'};ap.gaze=(.8,.36*(1-e(f,872,901))+.54*attempt)
  elif id=='D091':
   ap.hands['right']=(ax+61+22*u,ag-119-22*u);ap.kinds['right']='open'
  elif id=='D093':
   ap.hands['right']=(ax+61+10*u,ag-119-22*u);ap.kinds['right']='open'
  if id=='D095':
   ap.expr='tracking';ap.gaze=(.92,.63*(1-e(f,1064,1090)));ap.head=-5*pulse01(f,1048,1063,1090,1124)
  ar=actor(im,alley,'amin',ax,ag,ah,ap,bag_on=True)
  if hold:ar['restamp'](im,'right')
  aa={'root':[ax,ag,ah],'ankles':ar['ankles'],'rack_grip_error':math.dist(ar['grips']['right'],target) if hold else None,'rack_held':hold>=.999}
 # Keep whole staging across meaningful dialogue. A purposeful close detail
 # after D096 shows Taher's hand on the actual handle for the memory, not
 # arbitrary cropped heads/feet.
 if f>=1225:
  cam=(688,352,1.36);shot='Taher handle grip, memory anticipation'
 elif 599<=f<834:cam=(665,350,1.13);shot='new greeting / request'
 elif 834<=f<1051:cam=(694,359,1.10);shot='rear rack held / pedal attempt'
 else:cam=(670,352,1.09);shot='wide reaction / invitation'
 return settle(camera(im,*cam)),{'shot':shot,'cue':id,'bag':'shoulder','amin':aa,'taher_root':[tx,tg,th],'bike':b,'handle_grip_error':math.dist(tr['grips']['left'],b['grip']),'taher_ankles':tr['ankles'],'pedal_target':tp.feet.get('right') if attempt else None,'pedal_contact':math.dist(tr['ankles']['right'],tp.feet['right']) if attempt else None}
def render(f):
 assert 0<=f<1320
 return street_scene(f) if f<552 else invitation(f)
