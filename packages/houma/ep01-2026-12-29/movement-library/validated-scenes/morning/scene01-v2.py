"""Scene 1: 95s authored action and approved D001–D018, Light Tea original cast.
12fps drawings exposed twice in 24fps film. All scene layout and cues editable.
"""
from pathlib import Path
import sys,os,json,math
ROOT=Path(__file__).resolve().parent;os.chdir(ROOT)
sys.path.insert(0,str(ROOT/'original'))
os.environ['HOUMA_SOURCE']=str(ROOT/'original')
from PIL import Image,ImageDraw,ImageFilter,ImageFont,ImageChops,ImageOps
import numpy as np
from functools import lru_cache
import performance as P
from character_faces import mount
from character_look import install,set_light
from ghost_brow_patch import mount_correction
from cinema2 import CinemaFrame
from wardrobe import capless,cap_art
from gait import track as gait_track
import character_look as CL
mount(P);mount_correction(P);install(P,preset='terrace');set_light(P,'terrace')
W,H=1280,720;FPS=12;DUR=95;N=DUR*FPS
T=json.load(open('timing.json'));CUES=T['cues'];ENV=T['mouth_energy']
bed=Image.open('original/input/bedroom-bedside-clean.png').convert('RGBA')
kitchen=Image.open('art/kitchen-source.png').convert('RGB').resize((W,H),Image.Resampling.LANCZOS)

cinema=CinemaFrame(kitchen,preset='street',light=(-.7,-1),grain=.18)
bed_cinema=CinemaFrame(bed.convert('RGB'),preset='street',light=(-.7,-1),grain=.16)
# Original painted footwear is removed from closet floor only after retrieval.
sm=Image.new('L',(W,H));ImageDraw.Draw(sm).polygon([(875,516),(897,507),(944,506),(977,523),(978,551),(951,558),(872,550)],fill=255)
clone=Image.new('RGBA',(W,H));clone.paste(bed,(0,-40));bed_dressed=Image.composite(clone,bed,sm.filter(ImageFilter.GaussianBlur(2)))
dress_cinema=CinemaFrame(bed_dressed.convert('RGB'),preset='street',light=(-.7,-1),grain=.16)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def clamp(x): return max(0,min(1,x))
def e(t,a,b):
 x=clamp((t-a)/(b-a));return x*x*(3-2*x)
def lp(a,b,u):return a+(b-a)*u
def pair(a,b,u):return tuple(lp(x,y,u) for x,y in zip(a,b))
def hold(t,rows):
 for a,b in zip(rows,rows[1:]):
  if t<=b[0]:return pair(a[1:],b[1:],e(t,a[0],b[0]))
 return rows[-1][1:]
def blink(t,seq):return max(0,*[max(0,1-abs(t-x)/.12) for x in seq])
def active(t):
 return next((q for q in CUES if q['start']<=t<q['end']),None)
def energy(t):return ENV[min(len(ENV)-1,round(t*24))]
def crop(im,box):
 return im.crop(tuple(round(x) for x in box)).resize((W,H),Image.Resampling.LANCZOS).convert('RGB')
def cam(im,cx,cy,z):
 ww=W/2/z;hh=H/2/z;cx=max(ww,min(W-ww,cx));cy=max(hh,min(H-hh,cy))
 return crop(im,(cx-ww,cy-hh,cx+ww,cy+hh))
def shadow(im,box,opacity=65,blur=12):
 c=Image.new('RGBA',(W,H));ImageDraw.Draw(c).ellipse(box,fill=(41,25,15,opacity));im.alpha_composite(c.filter(ImageFilter.GaussianBlur(blur)))
def composite_actor(im,n,x,g,h,p,flip=False,cin=cinema):
 cel=Image.new('RGBA',(W,H));r=P.draw_actor(cel,n,x,g,h,p,flip);bb=cel.getbbox()
 if bb:cin.actor(im,cel.crop(bb),(bb[0],bb[1]),feet=[(v[0],v[1]+h*.015) for v in r['ankles'].values()],shadow=.83,wrap=.32)
 return r
def restamp(im,r,side):
 p=Image.new('RGBA',(W,H));r['restamp'](p,side);im.alpha_composite(p)
@lru_cache(maxsize=80)
def phone_art(on,angle=0,sz=1.,read=True):
 # Detailed readable display; separate planar prop transfers from bedside to hand.
 im=Image.new('RGBA',(150,245));d=ImageDraw.Draw(im)
 d.rounded_rectangle((3,3,147,242),radius=26,fill=(20,24,24),outline=(99,91,72),width=4)
 d.rounded_rectangle((11,16,139,227),radius=18,fill=(38,91,95) if on else (30,51,52))
 d.ellipse((67,7,81,14),fill=(4,7,10));d.rounded_rectangle((49,214,100,220),radius=3,fill=(109,130,125))
 if read:
  d.text((17,63),'08:15',font=ImageFont.truetype(FONT,36),fill=(255,238,193))
  if on:d.rounded_rectangle((20,137,130,185),radius=15,fill=(190,72,68));d.ellipse((64,151,86,173),outline=(255,239,208),width=4)
 z=im.resize((max(9,round(im.width*sz)),max(13,round(im.height*sz))),Image.Resampling.LANCZOS)
 return z.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
def stamp(im,tile,xy):
 im.alpha_composite(tile,(round(xy[0]-tile.width/2),round(xy[1]-tile.height/2)))
def table_phone(im,on):
 # Project exact rectangular phone to original table plane.
 surface=phone_art(on,0,1.)
 dst=np.array([[154,468],[205,456],[218,469],[166,483]],dtype=float)
 src=np.array([[0,0],[149,0],[149,244],[0,244]],dtype=float);A=[];b=[]
 for (x,y),(u,v) in zip(dst,src):
  A.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]]);b.extend([u,v])
 coeff=np.linalg.solve(np.asarray(A),b);im.alpha_composite(surface.transform((W,H),Image.Transform.PERSPECTIVE,coeff,Image.Resampling.BICUBIC))
@lru_cache(maxsize=10)
def prop(name):
 C=Image.new('RGBA',(300,300));d=ImageDraw.Draw(C)
 if name=='backpack':
  d.ellipse((55,268,255,290),fill=(40,28,29,70));d.rounded_rectangle((40,65,250,278),radius=48,fill=(44,67,69),outline=(27,31,30),width=8)
  d.rounded_rectangle((76,141,225,256),radius=25,fill=(62,87,83),outline=(36,48,46),width=5)
  d.arc((80,15,215,103),180,360,fill=(34,43,39),width=17);d.line((91,167,213,168),fill=(174,146,94),width=5);d.rectangle((155,167,181,176),fill=(169,134,82))
  for x in [58,235]:d.arc((x-14,80,x+31,274),80,275,fill=(103,124,108),width=4)
 elif name=='bread':
  d.ellipse((26,55,274,254),fill=(128,77,33),outline=(91,51,23),width=6);d.ellipse((34,44,267,237),fill=(224,171,84),outline=(169,109,50),width=4)
  for x,y,r in [(110,108,8),(150,150,6),(185,96,7),(92,174,9),(205,170,4),(146,82,6),(180,199,6)]:d.ellipse((x-r,y-r,x+r,y+r),fill=(171,112,47))
  d.arc((38,60,260,230),200,330,fill=(245,201,112),width=7)
 elif name=='oil':
  d.ellipse((16,84,284,224),fill=(230,214,169),outline=(116,94,58),width=6)
  d.ellipse((39,97,261,206),fill=(167,141,63),outline=(106,121,47),width=5)
  d.ellipse((67,112,237,187),fill=(192,158,55));d.arc((50,108,250,197),200,322,fill=(232,207,119),width=6)
 elif name=='teapot':
  d.arc((208,67,297,224),260,95,fill=(83,83,70),width=18);d.arc((212,73,291,215),260,95,fill=(217,211,180),width=11)
  d.polygon([(59,153),(15,85),(12,49),(55,79),(103,145)],fill=(161,159,135),outline=(65,63,57),width=5)
  d.ellipse((65,83,244,264),fill=(134,140,122),outline=(58,62,55),width=5)
  d.ellipse((83,87,214,259),fill=(220,210,174));d.ellipse((96,88,195,246),fill=(237,227,196));d.ellipse((92,64,215,111),fill=(158,158,133),outline=(71,70,64),width=5)
  d.ellipse((126,35,179,83),fill=(114,115,102),outline=(61,65,59),width=4)
  d.arc((82,110,224,243),20,157,fill=(115,108,82),width=3)
 elif name=='tea':
  # Glass, amber filling, translucent edge and light.
  d.ellipse((71,254,229,274),fill=(48,29,17,58));d.polygon([(69,60),(230,60),(208,250),(93,250)],fill=(202,207,184,175),outline=(104,93,74),width=5)
  d.polygon([(78,116),(221,116),(201,241),(101,241)],fill=(166,80,22,235))
  d.ellipse((78,104,221,128),fill=(194,116,42),outline=(239,171,70),width=3)
  d.ellipse((69,45,230,77),fill=(202,218,205,120),outline=(235,232,211),width=5)
  d.line((88,84,110,227),fill=(255,250,225,185),width=5)
 elif name=='foodbag':
  d.polygon([(65,39),(214,45),(248,267),(46,270)],fill=(199,160,101),outline=(110,76,43),width=6);d.polygon([(65,39),(104,92),(212,85),(214,45)],fill=(229,192,125),outline=(121,82,45),width=4)
  d.line((103,98,79,252),fill=(171,123,77),width=4);d.line((216,92,224,252),fill=(160,114,70),width=4)
 elif name=='keys':
  d.ellipse((70,34,172,136),outline=(72,66,54),width=17);d.ellipse((82,34,171,126),outline=(208,195,146),width=9)
  d.polygon([(125,119),(161,99),(246,200),(233,217),(210,190),(199,202),(183,185),(170,195)],fill=(184,169,117),outline=(71,65,49),width=5)
  d.rounded_rectangle((33,99,130,192),radius=16,fill=(49,68,66),outline=(31,32,30),width=7)
 else:raise ValueError(name)
 b=C.getbbox();return C.crop(b)
def item(im,name,xy,w,angle=0):
 p=prop(name);h=round(w*p.height/p.width*(.62 if name=='bread' and w>35 else 1));p=p.resize((max(1,round(w)),max(1,h)),Image.Resampling.LANCZOS)
 if angle:p=p.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
 stamp(im,p,xy)
def steam(im,x,y,t,amount=1):
 l=Image.new('RGBA',(W,H));d=ImageDraw.Draw(l)
 for i in range(3):
  pts=[(x+8*i+3*math.sin((y+k)/8+t*3+i),y-k) for k in range(1,36)]
  d.line(pts,fill=(250,240,208,round(50*amount)),width=2)
 im.alpha_composite(l.filter(ImageFilter.GaussianBlur(1.2)))
# Exact source avatar torso recolor for sleepwear while retaining alpha and
# approved geometry. Day striped body reappears after unobtrusive dressing cut.
origpart=P.R.part_img
def sleep_torso():
 im=origpart('amin','torso').convert('RGBA');a=np.array(im);rgb=a[:,:,:3].astype(float);lum=(.3*rgb[:,:,0]+.59*rgb[:,:,1]+.11*rgb[:,:,2])/255
 a[:,:,:3]=np.stack([(99+lum*113),(82+lum*108),(68+lum*101)],axis=2).astype(np.uint8);return Image.fromarray(a)
SLEEP=sleep_torso()
# Accessory/wardrobe state is explicit and source-pixel based. Fixed original
# approved face and body below the repaired scalp.
CAP_ON=False
NIGHT=True
SHOE_LEFT=False
SHOE_RIGHT=False
old_xhead=P._xhead
old_xpart=P._xpart
CAP_ART=cap_art(P);CAP_LAYER=cap_art(P,full=True)
CAP_ART.save('corrections/red-cap-source.png')
@lru_cache(maxsize=20)
def bare_material(expr,gx,gy,b,m,flip):
 src=capless(P._head('amin',expr,gx,gy,b,m))
 base=capless(P._head('amin',expr,0,0,0,0));return CL._apply(src,CL._field(base,'amin','head-'+expr,flip,'terrace'))
@lru_cache(maxsize=80)
def bare_stamp(expr,gx,gy,b,m,sc,ang,flip):
 im=bare_material(expr,gx,gy,b,m,flip)
 return P._warp(im,P.R.PARTS['amin','head-'+expr]['pivot_px'],sc,ang,flip)
def wardrobe_head(n,e,gx,gy,b,m,sc,ang,flip):
 return bare_stamp(e,gx,gy,b,m,sc,ang,flip) if n=='amin' and not CAP_ON else old_xhead(n,e,gx,gy,b,m,sc,ang,flip)
@lru_cache(maxsize=30)
def cloth_stamp(k,sc,ang,flip):
 if k=='torso':
  art=SLEEP
 else:
  art=P.R.part_img('amin',k).convert('RGBA');a=np.array(art);mask=a[:,:,3]>0;a[mask,:3]=np.asarray([145,135,119],np.uint8);art=Image.fromarray(a)
 return P._warp(art,P.R.PARTS['amin',k]['pivot_px'],sc,ang,flip)
@lru_cache(maxsize=4)
def shoe_raw(k):
 # Same approved foot pivot/outline extent, subtle leather upper and pale sole
 # makes the wardrobe action visible without altering the character design.
 a=P.R.part_img('amin',k).convert('RGBA');w,h=a.size;im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im)
 if k.endswith('left'):
  d.rounded_rectangle((5,14,80,40),radius=12,fill=(60,42,30),outline=(35,27,20),width=2);d.rounded_rectangle((8,32,79,40),radius=4,fill=(151,112,73));d.line((15,25,55,21),fill=(105,74,46),width=3)
 else:
  d.rounded_rectangle((5,14,81,40),radius=12,fill=(60,42,30),outline=(35,27,20),width=2);d.rounded_rectangle((6,32,79,40),radius=4,fill=(151,112,73));d.line((32,21,73,25),fill=(105,74,46),width=3)
 return im
@lru_cache(maxsize=50)
def shoe_stamp(k,sc,ang,flip):return P._warp(shoe_raw(k),P.R.PARTS['amin',k]['pivot_px'],sc,ang,flip)
def wardrobe_part(n,k,sc,ang,flip):
 if n=='amin' and (k=='torso' and NIGHT or k=='foot-left' and not SHOE_LEFT or k=='foot-right' and not SHOE_RIGHT):return cloth_stamp(k,sc,ang,flip)
 if n=='amin' and k.startswith('foot-'):return shoe_stamp(k,sc,ang,flip)
 return old_xpart(n,k,sc,ang,flip)
P._xhead=wardrobe_head;P._xpart=wardrobe_part
def cap_stamp(im,xy,w,ang=0):
 h=round(w*CAP_ART.height/CAP_ART.width);q=CAP_ART.resize((round(w),h),Image.Resampling.LANCZOS).rotate(ang,resample=Image.Resampling.BICUBIC,expand=True);stamp(im,q,xy)
def shirt_stamp(im,xy,w,ang=0):
 q=P.R.part_img('amin','torso');q=q.resize((round(w),round(w*q.height/q.width)),Image.Resampling.LANCZOS).rotate(ang,resample=Image.Resampling.BICUBIC,expand=True);stamp(im,q,xy)
def state(t):
 global CAP_ON,NIGHT,SHOE_LEFT,SHOE_RIGHT
 CAP_ON=t>=84.0;NIGHT=t<24.2;SHOE_LEFT=t>=31.45;SHOE_RIGHT=t>=32.65

def torso_stamp(cel,neck,s,ang,sleep=True):
 if sleep:
  m=P.R.PARTS['amin','torso'];P._place(cel,P._warp(SLEEP,m['pivot_px'],s,ang,False),neck)
 else:P._p(cel,'amin','torso',neck,s,ang,False)
def arm_draw(im,neck,s,body_ang,side,target,wrist_ang=0,kind='open'):
 at=P.R.attach('amin');p0=np.array(P.R.MAN['characters']['amin']['front']['neck'],float)
 v0=np.array(at['shoulder_'+side]);v1=np.array(at['elbow_'+side]);v2=np.array(at['wrist_'+side]);a=np.array(neck)+P._rot((v0-p0)*s,body_ang);l1=np.linalg.norm(v1-v0)*s;l2=np.linalg.norm(v2-v1)*s
 b,c=P.R.ik(a,np.asarray(target),l1,l2,pole=(-.9,.6) if side=='left' else (.9,.5))
 P._p(im,'amin','arm-'+side+'-upper',a,s,P._diff((v1-v0),b-a),False);P._p(im,'amin','arm-'+side+'-lower',b,s,P._diff((v2-v1),c-b),False);P._p(im,'amin','hand-'+side+'-'+kind,c,s,wrist_ang,False)
 return tuple(map(float,c))
def bedroom(t):
 im=bed.copy();item(im,'backpack',(1120,591),79);item(im,'keys',(990,565),27);cap_stamp(im,(1160,451),65,-8)
 rise=e(t,6.45,8.9);reach=e(t,1.8,3.12)*(1-e(t,3.24,3.72));rest=e(t,3.72,4.3);stretch=e(t,4.55,5.1)*(1-e(t,5.75,6.37))
 neck=pair((284,425),(294,369),rise);head_ang=lp(-55,2,rise);body_ang=lp(-67,-10,rise);s=.36
 # Sleep to sit: face and torso rotate separately, stable bedding foreground.
 shadow(im,(147,407,440,470),62)
 cel=Image.new('RGBA',(W,H));torso_stamp(cel,neck,s,body_ang,True)
 cover=Image.new('L',(W,H));ImageDraw.Draw(cover).polygon([(round(neck[0]+16),round(425+22*rise)),(510,435),(560,490),(265,505),(267,465)],fill=255)
 cel.putalpha(ImageChops.subtract(cel.getchannel('A'),cover));im.alpha_composite(cel)
 picked=e(t,11.4,12.02);phone_held=t>=11.4
 if not phone_held:table_phone(im,t<3.2)
 # Phone contact at alarm stop, rest and stretch, then lift handset.
 lt=hold(t,[(0,247,497),(1.8,247,497),(3.12,185,469),(3.24,185,469),(3.72,247,497),(4.55,247,497),(5.1,226,414),(5.75,226,414),(6.37,247,497),(8.9,224,422),(11.4,224,422),(12.02,240,369),(16.5,240,369),(18.0,248,430)])
 rt=hold(t,[(0,346,457),(4.55,346,457),(5.1,386,405),(5.75,386,405),(6.37,346,457),(8.9,362,411),(15.2,362,411),(16.6,386,375),(18.2,360,425)])
 arm=Image.new('RGBA',(W,H));c=arm_draw(arm,neck,s,body_ang,'left',lt,-70*reach,'open');arm_draw(arm,neck,s,body_ang,'right',rt,45*stretch,'open');im.alpha_composite(arm)
 ex='sad' if t<4.55 else 'neutral' if t<8.8 else 'tracking' if t<15.55 else 'shocked'
 b=8 if t<4.5 else round(8*blink(t,[5.65,8.8,10.6,13.8,15.1]))
 cue=active(t);m=round(energy(t)*8) if cue and cue['speaker']=='amin' else 0
 P._place(im,P._xhead('amin',ex,-4 if t<14 else 5,3,b,m,s,round(head_ang,1),False),neck)
 # Hand overlays screen at contact, phone itself follows the actual solved wrist
 # when lifted. Hand is clearly in physical contact, not floating separately.
 if reach>.9:im.alpha_composite(arm)
 if phone_held:
  ph=phone_art(False,round(lp(-75,-8,picked)),.16,True);stamp(im,ph,(c[0]-1,c[1]-13));im.alpha_composite(arm)
 # Wide first with warm window, actual bedside; alternate insert and reaction.
 if t<1.1:box=(0,0,1280,720)
 elif t<3.52:box=(2,205,650,569.5)
 elif t<6.45:box=(0,38,1120,668)
 elif t<8.9:box=(5,170,800,617.2)
 elif t<11.5:box=(30,156,620,487.9)
 elif t<14.6:box=(85,175,535,428.1)
 elif t<15.6:
  base=crop(bed,(100,240,530,481.875)).filter(ImageFilter.GaussianBlur(3)).convert('RGBA');ph=phone_art(False,5,1.55,True);stamp(base,ph,(625,355))
  # Held-phone insert: one original hand over lower casing, digits unobstructed.
  P._p(base,'amin','arm-left-lower',(835,710),2.25,160,False)
  hand=P.R.part_img('amin','hand-left-open');hand=hand.resize((90,150),Image.Resampling.LANCZOS).rotate(-45,resample=Image.Resampling.BICUBIC,expand=True);stamp(base,hand,(744,481))
  return base.convert('RGB'),{'shot':'phone-readable insert','clock':'08:15','phone_wrist':c,'phone_held':True,'alarm':False}
 else:box=(80,122,690,465.1)
 return crop(im,box),{'shot':'bedroom','phone_wrist':c,'alarm':t<3.2,'phone_held':phone_held}
def anchor(n,x,g,h,side,flip=False):
 at=P.R.attach(n);nx=P.R.MAN['characters'][n]['front']['neck'][0];gl=P.R.ground_local(n);k=at['ankle_'+side];sc=h/gl
 return (x+(-1 if flip else 1)*(k[0]-nx)*sc,g+(k[1]-gl)*sc)
def walking(t,start,end,path,flip=False):return gait_track(P,'amin',t,start,end,path,flip)
def authored_pose(t,n,expr='tracking',gaze=(.4,.05),head=0,lean=0,shift=0,squat=0,feet=None,hands=None,kinds=None,ga=None):
 q=active(t);m=energy(t) if q and q['speaker']==n else 0
 return P.Pose(expr=expr,gaze=gaze,head=head,lean=lean,shift=shift,squat=squat,feet=feet or {},hands=hands or {},kinds=kinds or {},blink=blink(t,[20.7,24.1,28.5,31.8,34.7,36.7]),mouth=m,elbows={'left':(-.8,.6),'right':(.8,.65)})
def dressing(t):
 im=dress_cinema.start();x,g,h=940,608,340
 if t<34.1:item(im,'backpack',(1120,591),80)
 if t<33.0:item(im,'keys',(990,578),26)
 # The same original red cap remains on the desk until packed for later.
 if t<34.1:cap_stamp(im,(1160,451),65,-8)
 for side in ('left','right'):
  if (side=='left' and not SHOE_LEFT) or (side=='right' and not SHOE_RIGHT):
   q=anchor('amin',x,g,h,side);sx=q[0]+(-17 if side=='left' else 17);P._place(im,shoe_stamp('foot-'+side,h/P.R.ground_local('amin'),0,False),(sx,q[1]))
 feet={};pose=None;receipt={'shot':'dress-search-exit','nightwear':NIGHT,'shoes':[SHOE_LEFT,SHOE_RIGHT],'cap':CAP_ON}
 if t<20.8:
  # Gray nightwear, realizes shoes do not belong on yet; stops reaching.
  u=e(t,19.2,19.8)*(1-e(t,20.0,20.7));pose=authored_pose(t,'amin','sad',(.2,.6),head=9,lean=12*u,squat=.09*u,hands={'right':(x+43,g-82)})
 elif t<24.7:
  # Real garment pick-up and pull-down; same day torso art moved from nearby
  # folded prop to neck pivot, only swaps source state when shirt covers body.
  take=e(t,20.9,21.65);lift=e(t,21.65,22.55);down=e(t,22.55,24.2)
  target=(x+42,g-132-28*lift);pose=authored_pose(t,'amin','tracking',(.4,.2),head=-3-5*lift,lean=5*lift,squat=.035,hands={'right':target,'left':(x-43,g-124-25*lift)})
 else:
  search=e(t,26.25,26.85)*(1-e(t,29.4,30.1));pose=authored_pose(t,'amin','tracking',(.6,.15),head=4+8*search,lean=4*search,squat=.025,hands={'right':(x+40,g-90-35*search),'left':(x-38,g-95)})
  # Actual sock foot raised into the matching static brown shoe; state switches
  # only after each planted ankle reaches its floor shoe.
  for side,win in [('left',(30.9,31.45)),('right',(32.0,32.65))]:
   q=anchor('amin',x,g,h,side);u=e(t,win[0],win[1]);lift=17*math.sin(math.pi*u) if win[0]<=t<win[1] else 0
   feet[side]=(q[0]+(-17 if side=='left' else 17)*u,q[1]-lift)
  if 30.65<=t<32.85:
   pose.feet=feet;pose.squat=.065;pose.lean=9;pose.head=14
  if 32.85<=t<34.1:
   pose.hands={'right':(x+55,g-75)};pose.kinds={'right':'grip'};pose.squat=.04
  if t>=35.3:
   walk=walking(t,35.3,38.1,((940,608,340),(1100,584,315)))
   x,g,h=walk['x'],walk['g'],walk['h'];phase=walk['arm_phase']
   pose.feet=walk['feet'];pose.lean=walk['lean'];pose.squat=walk['squat'];pose.shift=walk['shift']
   pose.hands={'right':(x+h*.15,g-h*.34+phase*h*.035),'left':(x-h*.15,g-h*.36-phase*h*.035)}
   receipt['gait']=walk
 ar=composite_actor(im,'amin',x,g,h,pose,False,dress_cinema)
 if 'gait' in receipt:receipt['actual_ankles']=ar['ankles']
 if 20.8<=t<24.2:
  # Move exact shirt prop from desk to raised hands then lower over torso.
  k=ar['grips']['right'];u=e(t,21.7,22.55);v=e(t,22.55,24.2)
  pos=pair((k[0]+16,k[1]-5),(ar['neck'][0],ar['neck'][1]+42),u)
  pos=pair(pos,(ar['neck'][0],ar['neck'][1]+47),v)
  shirt_stamp(im,pos,lp(69,103,u),lp(-22,0,v));restamp(im,ar,'right')
 if 33.0<=t<34.1:item(im,'keys',ar['grips']['right'],23);restamp(im,ar,'right')
 if t>=34.1:
  # Cap visibly packed above the carried backpack, not worn before leaving.
  pos=ar['grips']['left'];item(im,'backpack',(pos[0]-8,pos[1]+24),58);cap_stamp(im,(pos[0]-5,pos[1]+3),43,-8);restamp(im,ar,'left')
 if 30.6<=t<32.85:
  return crop(im,(825,481,1090,630.0625)),{**receipt,'shot':'shoe dressing','ankles':ar['ankles']}
 if 20.8<=t<24.7:return cam(im,975,440,1.65),{**receipt,'shot':'shirt held and pulled on'}
 if 32.85<=t<34.0:return cam(im,975,505,1.5),{**receipt,'shot':'keys discovered and picked up'}
 return cam(im,975,415,1.35),receipt
# Original empty table foreground plate. Preserve table and chair structure
# over lower actor bodies, then stamp registered props and hand occlusion.
tablemask=Image.new('L',(W,H));td=ImageDraw.Draw(tablemask)
td.polygon([(466,526),(468,508),(518,492),(620,490),(718,492),(799,503),(814,524),(813,549),(789,568),(486,568),(464,548)],fill=255)
td.polygon([(491,556),(510,556),(505,687),(489,687)],fill=255);td.polygon([(770,552),(786,552),(789,687),(771,687)],fill=255)
TABLE=kitchen.convert('RGBA');TABLE.putalpha(tablemask.filter(ImageFilter.GaussianBlur(.5)))
dm=Image.new('L',(W,H));ImageDraw.Draw(dm).polygon([(1201,0),(1280,0),(1280,720),(1234,570),(1208,540)],fill=255);DOOR=kitchen.convert('RGBA');DOOR.putalpha(dm.filter(ImageFilter.GaussianBlur(.6)))
def kitchen_scene(t):
 im=cinema.start()
 cue=active(t);sp=None if cue is None else cue['speaker'];mi=energy(t)
 ag=649;sg=646;ah=348;sh=360
 # Amin enters from hallway, settles beside chair and table. Opposite characters
 # shift attention independently; no periodic gesture is used.
 walkinfo=None
 if t<39.8:
  walkinfo=walking(t,38.1,39.8,((485,649,348),(375,649,348)),True)
 elif 81.3<=t<83.7:
  walkinfo=walking(t,81.3,83.7,((375,649,348),(505,649,348)))
 elif 83.7<=t<84.3:
  # Motivated cut to doorway after cap insert; no on-screen crossing 600px.
  walkinfo=walking(t,83.7,84.3,((1010,631,336),(1030,631,336)))
 elif 92<=t:
  walkinfo=walking(t,92,94.8,((1030,631,336),(1300,500,245)))
 if walkinfo:ax,ag,ah,af=walkinfo['x'],walkinfo['g'],walkinfo['h'],walkinfo['feet']
 elif t>=84.3:ax,ag,ah,af=1030,631,336,{}
 else:ax,af=375,{}
 sx=888
 if t<49:se='tracking'
 elif t<54.6:se='deadpan'
 elif t<59.3:se='deadpan'
 elif t<65.5:se='happy'
 elif t<75:se='tracking'
 else:se='happy' if sp!='souad' else 'tracking'
 ae='tracking' if t<61 else 'neutral' if t<65 else 'shocked' if t<66.6 else 'wince' if t<67.0 else 'sheepish' if t<73.6 else 'happy' if sp!='amin' else 'tracking'
 # Distinct speech gestures: mother mild correction, Amin anxious question,
 # apologetic confession, mother places food, hand-supported tea sip, paper bag.
 talk_a=0
 for a,b in [(43.2,45.5),(50.2,54.1),(71,74.4),(84.3,87.4)]:
  talk_a=max(talk_a,e(t,a,a+.4)*(1-e(t,b-.35,b)))
 talk_s=0
 for a,b in [(46.5,49.5),(55,59.4),(67.2,70.1),(75.3,78.9),(88,91.3)]:
  talk_s=max(talk_s,e(t,a,a+.4)*(1-e(t,b-.35,b)))
 seated=.135*e(t,39.6,40.2)*(1-e(t,81.0,81.5))
 # Prepared food placed through purposeful action; tea cup lifted to the
 # visible mouth region and replaced with explicit registered grip.
 bite_u=e(t,60.95,61.6)*(1-e(t,62.0,62.55))
 tea_u=e(t,62.7,63.5)*(1-e(t,64.7,65.25))
 aa=(ax+51+23*talk_a,ag-112-43*talk_a);ap=(ax-48,ag-116)
 if 60.9<t<62.58:aa=pair((490,538),(ax+23,ag-144),bite_u)
 if 62.58<t<66:aa=pair((507,538),(ax+23,ag-144),tea_u)
 if walkinfo:
  ph=walkinfo['arm_phase'];aa=(ax+ah*.15,ag-ah*.32+ah*.05*ph);ap=(ax-ah*.15,ag-ah*.34-ah*.05*ph)
 if 81.4<=t<82.35:aa=pair((480,520),(ax+45,ag-156),e(t,81.67,82.23))
 offer=e(t,75.8,77.3)*(1-e(t,79.0,79.7));bag_x=lp(745,532,offer)
 bp=(sx-67-23*talk_s,sg-113-47*talk_s)
 if 59<t<60.7:bp=pair((sx-57,sg-126),(728,524),e(t,59,60.2))
 if 75.5<t<79.7:bp=pair((sx-60,sg-125),(bag_x+5,528),e(t,75.5,76.6))
 # Place mother nearer to real tabletop using anchored hand.
 sr=composite_actor(im,'souad',sx,sg,sh,P.Pose(expr=se,gaze=(-.78,.2 if offer else -.05),head=-4-5*talk_s,lean=-4*talk_s,shift=-.008*talk_s,blink=blink(t,[38.7,42.2,49.6,54.9,61.2,65.8,70.5,74.6,81.3,87.6,91.6]),mouth=mi if sp=='souad' else 0,hands={'right':bp},kinds={'right':'grip' if 59<t<60.7 or 75.5<t<79.7 else 'open'},elbows={'right':(-.8,.65)}),True)
 ar=composite_actor(im,'amin',ax,ag,ah,P.Pose(expr=ae,gaze=(.65,.22 if tea_u else -.06),head=5*tea_u-4*talk_a,lean=walkinfo['lean'] if walkinfo else 4*talk_a-3*tea_u,shift=walkinfo['shift'] if walkinfo else .012*talk_a,squat=(walkinfo['squat']+(.018 if t>=92 else 0)) if walkinfo else seated,blink=blink(t,[39.3,41.5,45.7,48.3,53.5,56.8,60.8,63.9,67.1,72.3,77.0,80.1,86.9,90.5]),mouth=mi if sp=='amin' else 0,hands={'right':aa,'left':ap},kinds={'right':'grip' if tea_u>.05 or 60.9<t<66 or 81.4<=t<82.35 else 'open'},feet=af,elbows={'right':(.75,.7)}),t<39.8)
 # Table artwork in front of resting bodies, while visible hands come forward.
 im.alpha_composite(TABLE)
 if t>=59.8:
  item(im,'bread',(493,536),72);item(im,'oil',(610,540),65)
  if 61.0<t<62.25:
   k=ar['grips']['right'];item(im,'bread',(k[0]+6,k[1]-7),20);restamp(im,ar,'right')
 if 59.0<=t<60.7:
  k=sr['grips']['right'];item(im,'teapot',(k[0]-11,k[1]-13),74);restamp(im,sr,'right')
 elif t>=60.7:item(im,'teapot',(745,507),75)
 if t>=60.7:
  if tea_u>.02:
   k=ar['grips']['right'];item(im,'tea',(k[0]+4,k[1]-10),24);restamp(im,ar,'right');steam(im,k[0]+4,k[1]-34,t,.7)
  else:item(im,'tea',(507,513),28);steam(im,507,484,t,.9)
 if 75.5<t<79.1:
  k=sr['grips']['right'];item(im,'foodbag',(k[0]-10,k[1]+16),64);restamp(im,sr,'right')
 elif 79.1<=t<80.4:
  k=ar['grips']['right'];item(im,'foodbag',(k[0]+9,k[1]+15),64);restamp(im,ar,'right')
 if t<81.67:cap_stamp(im,(480,511),56,-8)
 if 79.1<t<83.7:item(im,'backpack',(ax-48,ag-64),76)
 if 83.7<=t:
  k=ar['grips']['left'];item(im,'backpack',(k[0]-12,k[1]+20),64);restamp(im,ar,'left')
 if t>=91.8:im.alpha_composite(DOOR)
 # Cinematic camera changes follow speech and action. Wide composition anchors
 # table and doorway; closeups are motivated by punchline or object contact.
 if 81.7<=t<84.0:
  # A single tabletop insert and head-bow cap-on action, cut to exterior-ready actor.
  base=crop(im,(180,240,800,588.75)).convert('RGBA');headu=e(t,82.2,83.7)
  # Camera-space close actor: exact capless face and original hat separately.
  if t<82.35:
   k=ar['grips']['right'];cap_stamp(base,((k[0]-180)*W/620,(k[1]-240)*H/348.75-12),112,-12)
   return base.convert('RGB'),{'shot':'cap pickup from table','cap_on':False,'gait':walkinfo,'actual_ankles':ar['ankles']}
  # The close framing permits a real hand grasp at brim while the head bows.
  # Source face remains the same; no extra full-body image swap.
  base=crop(im,(210,255,770,570)).filter(ImageFilter.GaussianBlur(2)).convert('RGBA')
  # Clear the old actor area with actual clean plate; then draw exact head/torso.
  base=crop(kitchen.convert('RGBA'),(210,255,770,570)).convert('RGBA')
  neck=(555,510+35*headu);sc=.76;ang=24*headu
  P._p(base,'amin','torso',neck,sc,3,False);P._place(base,bare_stamp('tracking',-4,2,0,0,sc,round(ang,1),False),neck)
  # Exact cap layer is registered to the original head pivot. During the
  # lift the whole layer is offset; at completion zero offset means exact
  # original cap/head attachment. Hand sits on the real brim geometry.
  lift=e(t,82.35,83.7);offset=np.array([318*(1-lift),288*(1-lift)])
  cap_pos=np.array(neck)+offset;P._place(base,P._warp(CAP_LAYER,P.R.PARTS['amin','head-neutral']['pivot_px'],sc,ang,False),cap_pos)
  brim=np.array([66,171])-np.array(P.R.PARTS['amin','head-neutral']['pivot_px'])
  contact=cap_pos+P._rot(brim*sc,ang)
  hand=P.R.part_img('amin','hand-right-grip');hand=hand.resize((65,95),Image.Resampling.LANCZOS).rotate(-55,resample=Image.Resampling.BICUBIC,expand=True)
  if lift<.99:stamp(base,hand,(contact[0],contact[1]+13))
  return base.convert('RGB'),{'shot':'cap placed on bowed head','cap_on':False,'hat_progress':lift,'hand_on_brim':True}
 if t<39.5:box=(0,0,1280,720);shot='kitchen wide arrival'
 elif t<42.8:box=(210,150,1070,633.75);shot='greeting two-shot'
 elif t<46.4:box=(120,267,750,621.375);shot='Amin fears missing bus'
 elif t<50.1:box=(560,233,1190,587.375);shot='mother asks'
 elif t<54.9:box=(135,248,785,613.625);shot='Amin confession'
 elif t<59.3:box=(545,230,1175,584.375);shot='mother dry reply'
 elif t<62.7:box=(260,260,1010,681.875);shot='breakfast placed'
 elif t<65.0:box=(145,260,765,608.75);shot='tea sip'
 elif t<67.0:box=(115,254,745,608.375);shot='hot tea reaction'
 elif t<70.5:box=(540,237,1170,591.375);shot='Souad warns'
 elif t<75.2:box=(210,155,1080,644.375);shot='joke over table'
 elif t<80.5:box=(250,225,1020,658.125);shot='pack breakfast'
 elif t<83.7:box=(100,235,900,685);shot='checks bag'
 elif t<92:box=(555,230,1280,637.8125);shot='farewell at door'
 else:box=(550,155,1280,565.625);shot='exit toward stairs'
 return crop(im,box),{'shot':shot,'speaker':sp,'amin_hand':ar['grips']['right'],'souad_hand':sr['grips']['right'],'tea_u':tea_u,'cap_on':CAP_ON,'gait':walkinfo,'actual_ankles':ar['ankles']}
def render(f):
 t=f/FPS;state(t)
 if t<19:r=bedroom(t)
 elif t<38.1:r=dressing(t)
 else:r=kitchen_scene(t)
 return r
if __name__=='__main__':
 pre='--preflight' in sys.argv
 seq=[int(t*FPS) for t in [0,2.2,3.2,5.2,7.7,9.7,12.6,15.3,16.6,20,22,27,31.5,34.4,37.1,38.8,40.1,44,47.5,52,56.7,60.2,62.2,64,65.8,68.8,72.5,76.8,79.5,82,85.3,89.6,93.5]] if pre else range(int(sys.argv[1]),int(sys.argv[2]))
 path=Path('preflight' if pre else 'frames');path.mkdir(exist_ok=True);rec=[]
 for f in seq:
  im,r=render(f);im.save(path/f'{f:04}.jpg',quality=95,subsampling=0);rec.append({'frame12':f,**r})
  if pre or f%24==0:print(f,r['shot'],flush=True)
 (path/f'receipt-{seq[0]}-{seq[-1]}.json').write_text(json.dumps(rec,indent=2))
