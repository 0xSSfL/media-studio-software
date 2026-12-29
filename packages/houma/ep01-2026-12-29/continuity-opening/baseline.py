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
def table_phone(im,on,pick=0,grip=None):
 # Project exact rectangular phone to original table plane.
 surface=phone_art(on,0,1.)
 dst=np.array([[154,468],[205,456],[218,469],[166,483]],dtype=float)
 if grip is not None:
  # Rotate continuously off the tabletop about the edge held by the left thumb.
  final=np.array([[-18,-35],[10,-31],[3,13],[-24,9]],float)
  dst=(dst-[204,469])*(1-pick)+final*pick+np.array(grip)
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
 im=P._part('amin','torso')[0].convert('RGBA');a=np.array(im);rgb=a[:,:,:3].astype(float);lum=(.3*rgb[:,:,0]+.59*rgb[:,:,1]+.11*rgb[:,:,2])/255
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
 return CL._apply(src,field(expr,flip))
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
 CAP_ON=t>=83.42;NIGHT=t<23.58;SHOE_LEFT=t>=31.45;SHOE_RIGHT=t>=32.65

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
 im=bed_dressed.copy();folded(im);floorprops(im,t)
 rise=e(t,6.45,8.9);reach=e(t,1.8,3.12)*(1-e(t,3.24,3.72));rest=e(t,3.72,4.3);stretch=e(t,4.55,5.1)*(1-e(t,5.75,6.37))
 neck=pair((284,425),(294,369),rise);head_ang=lp(-55,2,rise);body_ang=lp(-67,-10,rise);s=.36
 picklean=e(t,10.55,11.34)*(1-e(t,11.48,12.33))
 neck=pair(neck,(262,405),picklean);head_ang-=14*picklean;body_ang-=9*picklean
 # Sleep to sit: face and torso rotate separately, stable bedding foreground.
 shadow(im,(147,407,440,470),62)
 cel=Image.new('RGBA',(W,H));torso_stamp(cel,neck,s,body_ang,True)
 cover=Image.new('L',(W,H));ImageDraw.Draw(cover).polygon([(round(neck[0]+16),round(425+22*rise)),(510,435),(560,490),(265,505),(267,465)],fill=255)
 cel.putalpha(ImageChops.subtract(cel.getchannel('A'),cover));im.alpha_composite(cel)
 # Throw rolls away across the lap. Texture is sampled from this same bedding.
 lift=e(t,1.44,2.1)*(1-e(t,2.2,2.76))
 fx=round(300-11*lift-63*rise);fy=round(408+20*rise-10*lift)
 quilt=bed.crop((549,419,765,512)).resize((280,78),Image.Resampling.LANCZOS)
 clip=Image.new('L',quilt.size);d=ImageDraw.Draw(clip)
 d.polygon([(0,12),(17,3),(58,0),(123,10),(195,9),(274,16),(277,64),(175,70),(103,75),(46,76),(11,57)],fill=255)
 quilt.putalpha(clip.filter(ImageFilter.GaussianBlur(2)));im.alpha_composite(quilt,(fx,fy))
 picked=e(t,11.42,12.17);phone_held=t>=11.42
 if not phone_held:table_phone(im,t<3.2)
 # Phone contact at alarm stop, rest and stretch, then lift handset.
 lt=hold(t,[(0,247,497),(1.8,247,497),(3.12,185,469),(3.24,185,469),(3.72,247,497),(4.55,247,497),(5.1,226,414),(5.75,226,414),(6.37,247,497),(8.9,224,422),(10.55,218,427),(11.32,204,469),(11.46,204,469),(12.13,229,380),(12.56,248,349),(13.32,236,362),(13.95,253,350),(14.54,244,352),(15.62,244,352),(16.12,207,378),(17.51,239,414),(18.35,239,407),(18.95,265,431)])
 rt=hold(t,[(0,346,457),(4.55,346,457),(5.1,386,405),(5.75,386,405),(6.37,346,457),(8.9,362,411),(11.38,333,429),(12.53,362,411),(13.1,338,333),(13.36,318,337),(13.78,362,411),(15.2,362,411),(16.6,386,375),(18.2,360,425)])
 arm=Image.new('RGBA',(W,H));c=arm_draw(arm,neck,s,body_ang,'left',lt,-70*reach+60*picked,'grip' if t>=11.28 else 'open');arm_draw(arm,neck,s,body_ang,'right',rt,45*stretch,'open');im.alpha_composite(arm)
 ex='sad' if t<4.55 else 'neutral' if t<8.8 else 'tracking' if t<15.55 else 'shocked'
 b=8 if t<4.5 else round(8*blink(t,[5.65,8.8,10.6,13.8,15.1]))
 cue=active(t);m=round(energy(t)*8) if cue and cue['speaker']=='amin' else 0
 P._place(im,P._xhead('amin',ex,-4 if t<14 else 5,3,b,m,s,round(head_ang,1),False),neck)
 # Hand overlays screen at contact, phone itself follows the actual solved wrist
 # when lifted. Hand is clearly in physical contact, not floating separately.
 if reach>.9 or 12.65<t<13.75:im.alpha_composite(arm)
 if phone_held:
  table_phone(im,False,picked,c);im.alpha_composite(arm)
 # Wide first with warm window, actual bedside; alternate insert and reaction.
 if t<1.1:box=(0,0,1280,720)
 elif t<3.52:box=(2,205,650,569.5)
 elif t<6.45:box=(0,38,1120,668)
 elif t<8.9:box=(5,170,800,617.2)
 elif t<12.3:box=(22,182,622,519.5)
 elif t<14.6:box=(64,171,562,451.125)
 elif t<15.6:
  base=crop(bed,(100,240,530,481.875)).filter(ImageFilter.GaussianBlur(3)).convert('RGBA');ph=phone_art(False,5,1.55,True);stamp(base,ph,(625,355))
  # Held-phone insert: one original hand over lower casing, digits unobstructed.
  P._p(base,'amin','arm-left-lower',(835,710),2.25,160,False)
  hand=P.R.part_img('amin','hand-left-open');hand=hand.resize((90,150),Image.Resampling.LANCZOS).rotate(-45,resample=Image.Resampling.BICUBIC,expand=True);stamp(base,hand,(744,481))
  return base.convert('RGB'),{'shot':'phone-readable insert','clock':'08:15','phone_wrist':c,'phone_held':True,'alarm':False}
 else:box=(39,151,635,486.25)
 return crop(im,box),{'shot':'bedroom','pickup':picked,'phone_wrist':c,'alarm':t<3.2,'phone_held':phone_held}
def anchor(n,x,g,h,side,flip=False):
 at=P.R.attach(n);nx=P.R.MAN['characters'][n]['front']['neck'][0];gl=P.R.ground_local(n);k=at['ankle_'+side];sc=h/gl
 return (x+(-1 if flip else 1)*(k[0]-nx)*sc,g+(k[1]-gl)*sc)
def walking(t,start,end,path,flip=False):return gait_track(P,'amin',t,start,end,path,flip)
def authored_pose(t,n,expr='tracking',gaze=(.4,.05),head=0,lean=0,shift=0,squat=0,feet=None,hands=None,kinds=None,ga=None):
 q=active(t);m=energy(t) if q and q['speaker']==n else 0
 return P.Pose(expr=expr,gaze=gaze,head=head,lean=lean,shift=shift,squat=squat,feet=feet or {},hands=hands or {},kinds=kinds or {},blink=blink(t,[20.7,24.1,28.5,31.8,34.7,36.7]),mouth=m,elbows={'left':(-.8,.6),'right':(.8,.65)})
# Continuity in original 1280 x 720 world, 12 exposed drawings per second.
RIGHT=(950,597);LEFT=(864,597); KEY=(989,594);HANDLE=(1021,530)
BED_FOLD=(752,425,832,431)
def drop(im,xy,rx,ry,alpha=99):
 x,y=xy
 pad=12;layer=Image.new("RGBA",(rx*2+2*pad,ry*2+2*pad))
 ImageDraw.Draw(layer).ellipse((pad,pad,2*rx+pad,2*ry+pad),fill=(30,16,11,alpha))
 im.alpha_composite(layer.filter(ImageFilter.GaussianBlur(3)),(round(x-rx-pad),round(y-ry-pad)))
@lru_cache(None)
def slipper(side):
 # Open leather heel, canvas top and stitched sole, same pivot as the foot rig.
 q=Image.new('RGBA',(148,78));d=ImageDraw.Draw(q)
 d.rounded_rectangle((4,42,141,73),14,fill='#ac7445',outline='#341d18',width=5)
 d.rounded_rectangle((4,24,141,61),17,fill='#713c25',outline='#351f19',width=5)
 d.ellipse((66,8,138,40),fill='#301b19',outline='#351e17',width=4)
 d.arc((66,9,137,40),0,180,fill='#bf8051',width=6)
 d.polygon([(8,43),(24,21),(66,9),(81,33),(100,47),(58,52)],fill='#8b5131')
 for x in (43,57,71):d.line((x,20,x+10,33),fill='#efd59a',width=5)
 d.line((14,56,127,56),fill='#d59d62',width=3)
 if side=='right':q=ImageOps.mirror(q)
 return q
def loafer(im,side,ankle,k=1,angle=0):
 q=slipper(side);P._place(im,P._warp(q,[103 if side=='left' else 45,34],.228*k,angle,False),ankle)
def bag(im,grip,width=65,angle=0):
 art=prop('backpack');P._place(im,P._warp(art,[107,10],width/art.width,angle,False),grip)
def ring(im,pt,a=0):
 art=prop('keys');P._place(im,P._warp(art,[98,52],.156,a,False),pt)
def floorprops(im,t):
 for side,q in [('left',LEFT),('right',RIGHT)]:
  if (side=='left' and t<31.45) or (side=='right' and t<32.65):
   drop(im,(q[0]+(-6 if side=='left' else 6),605),19,4)
   loafer(im,side,q)
 if t<33.13:drop(im,(990,603),16,4);ring(im,KEY,8)
 if t<34.75:drop(im,(1021,609),35,6);bag(im,HANDLE)
def curvecloth(im,l,r,depth,roll=0,fold=0,neck=0,thread=0,fade=1):
 # Piecewise curved bands around a hollow neckline. Thumb anchors are the
 # ends of the gathered shoulder seams. The hem follows with a short delay.
 x0,y0=l;x1,y1=r
 if x1<x0+9:return
 w=x1-x0;top=min(y0,y1)-72;left=x0-45
 q=Image.new('RGBA',(round((w+116)*3),round((abs(y1-y0)+depth+177)*3)));d=ImageDraw.Draw(q)
 def xy(u,v):
  s=(u-.5)*2;f=(1-s*s)
  x=x0+w*u+neck*(s*(10*math.sin(4.5*v)-10*v)+5*math.sin(2*v+1))+(s*(6*math.sin(v*3.14)-v*roll*6-20*neck*v+2*math.sin(5*v+u*3))+v*(8*fold+1.5*math.sin(u*12.6)))
  y=y0+(y1-y0)*u+v*depth+neck*(s*5*math.cos(v*6)+2.3*math.sin(u*10+v*3))+f*(4+roll*9+4*v+neck*(8*math.sin(v*4.4)+5))+fold*(2*math.sin(7*u+v*3)+v*7)-roll*47*(1-v)
  return (round(3*(x-left)),round(3*(y-top)))
 def band(a,b,col):
  edges=[xy(i/36,a)for i in range(37)]
  if neck>0:edges+=[xy(1,lp(a,b,i/32)) for i in range(1,32)]
  edges+=[xy(i/36,b)for i in range(36,-1,-1)]
  if neck>0:edges+=[xy(0,lp(b,a,i/32)) for i in range(1,32)]
  d.polygon(edges,fill=col)
 def seam(v,col,width):
  d.line([xy(i/36,v) for i in range(37)],fill=col,width=width)
 dark='#08473f';teal='#109587';ivory='#fbeaca'
 for s in (0,1):
  a,b=xy(s,.47*neck);t=2*s-1;lenx=(18+8*neck-15*thread)*3
  d.polygon([(a-48*t,b-7),(a+lenx*t,b+31),(a+(lenx-23)*t,b+90),(a-55*t,b+65)],fill='#077366',outline=dark,width=3)
  d.line([(a+(lenx-9)*t,b+27),(a+(lenx-30)*t,b+84)],fill=ivory,width=5)
 band(0,1,teal)
 for st in (.117,.424,.735):band(st,st+.14,ivory)
 seam(0,dark,5);seam(.965,'#096a60',4);seam(1,dark,4)
 for sg in (0,1):
  d.line([xy(sg,v/30)for v in range(31)],fill=dark,width=4)
  side=[xy(sg,v/30)for v in range(31)]+[xy(.08+.84*sg,v/30) for v in range(30,-1,-1)]
  if neck>0:
   glaze=Image.new('RGBA',q.size);ImageDraw.Draw(glaze).polygon(side,fill=(7,60,56,round(75*neck)));q.alpha_composite(glaze)
  else:d.polygon(side,fill=None)
 for a in (.03,.20,.81,.925):
  d.line([xy(a,.7),xy(a+.012,.86),xy(a,.99)],fill='#176e68',width=2)
 # Foreshortened rib collar, changing depth as he pokes through.
 cx,cy=xy(.5,0);rx=(.18+.265*neck)*w*3;ry=(5+7*neck)*3
 d.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill='#153738',outline=dark,width=5)
 d.arc((cx-rx,cy-ry,cx+rx,cy+ry),0,180,fill='#21b6a2',width=6)
 if fold>.4:
  d.line([xy(.61,.04),xy(.6,.7),xy(.63,.99)],fill='#14796c',width=4)
 if fade<1:q.putalpha(q.getchannel('A').point(lambda x:round(x*fade)))
 im.alpha_composite(q.resize((round(q.width/3),round(q.height/3)),Image.Resampling.LANCZOS),(round(left),round(top)))
def folded(im):
 drop(im,(795,464),44,8,128);curvecloth(im,BED_FOLD[:2],BED_FOLD[2:],34,fold=1)
def dressed_foot(n,k,sc,ang,flip):
 if n=='amin' and k.startswith('foot-'):
  left=k.endswith('left')
  if (SHOE_LEFT if left else SHOE_RIGHT):
   return P._warp(slipper('left' if left else 'right'),[103 if left else 45,34],.228*sc*1030/344,ang,flip)
  a=Image.new('RGBA',(85,45));d=ImageDraw.Draw(a)
  d.rounded_rectangle((23,11,78,40),radius=14,fill='#e5d7b9',outline='#563e35',width=3)
  d.line((55,19,75,19),fill='#a1967c',width=4)
  if not left:a=ImageOps.mirror(a)
  return P._warp(a,[68 if left else 17,16],sc,ang,flip)
 return wardrobe_part(n,k,sc,ang,flip)
P._xpart=dressed_foot
@lru_cache(maxsize=20)
def field(expr,flip):
 base=capless(P._head('amin',expr,0,0,0,0))
 return CL._field(base,'amin','head-'+expr,flip,'terrace')
def bridge(im,r,side,target,kind='grip',wrist=0,s=.334):
 # Camera-side forearm goes back in front of the fabric from its joint.
 a=np.array(r['shoulders'][side]);at=P.R.attach('amin')
 u=np.array(at['elbow_'+side])-at['shoulder_'+side];v=np.array(at['wrist_'+side])-at['elbow_'+side]
 b,c=P.R.ik(a,np.array(r['wrists'][side]),np.linalg.norm(u)*s,np.linalg.norm(v)*s,pole=(-.8,.6) if side=='left' else (.8,.65))
 P._p(im,'amin','arm-'+side+'-lower',b,s,P._diff(v,c-b),False)
 restamp(im,r,side)


chairmask=Image.new('L',(W,H));ImageDraw.Draw(chairmask).polygon([(1030,442),(1046,437),(1075,476),(1280,454),(1280,720),(1058,720)],fill=255)
CHAIR=bed.copy();CHAIR.putalpha(chairmask.filter(ImageFilter.GaussianBlur(.7)))
def dressing(t):
 im=dress_cinema.start();x,g,h=908,605,344
 floorprops(im,t)
 if t<21.08:folded(im)
 if t<21.08:
  # Handset travels in with him. He slips it into the front pocket.
  phone=e(t,19.04,19.64)
 def pulse(a,b,c,d):return e(t,a,b)*(1-e(t,c,d))
 mistake=pulse(19.05,19.53,19.93,20.43)
 reach=pulse(20.29,21.03,21.21,21.96)
 tuck=pulse(21.97,22.58,22.94,23.66)
 search=pulse(25.48,26.67,28.85,29.8)
 stoop=pulse(32.69,33.1,33.32,34.03)
 pack=pulse(33.6,34.06,34.83,35.32)
 lstep=e(t,30.79,31.45);rstep=e(t,31.93,32.65)
 def foot(q,f,u,up):
  a=pair(q,f,u);return (a[0],a[1]-up*math.sin(math.pi*u))
 feet={'left':foot((891,597),LEFT,lstep,27),'right':foot((925,597),RIGHT,max(mistake*.91,rstep),21)}
 # Pass over the opening, then lower the sock into it with body weight on the other foot.
 lsin=math.sin(math.pi*lstep);rsin=math.sin(math.pi*rstep)
 load=lsin-rsin
 shift=-.047*mistake-.026*reach+.043*load+.023*stoop+.05*pack+.023*search
 squat=.009+.012*mistake+.018*reach+.047*tuck+.012*search+.008*(lsin+rsin)+.146*stoop+.046*pack
 lean=-5*mistake-9*reach+3*tuck+9*search+4*load+40*stoop+18*pack
 head=hold(t,[(19,7),(19.55,13),(19.9,3),(20.22,12),(20.7,-4),(21.1,-3),(21.9,2),(22.42,-6),(22.8,4),(23.38,8),(24.45,2),(25.1,12),(25.87,-5),(27.3,5),(28.05,-8),(29.25,2),(30.36,-5),(30.76,8),(31.52,-8),(32.46,10),(33.17,-23),(34,0),(35.3,1)])[0]
 ex='shocked' if t<19.4 else 'tracking' if t<19.82 else 'wince' if t<20.37 else 'tracking' if t<22.12 else 'wince' if t<23.22 else 'sheepish' if t<24.4 else 'tracking' if t<27.1 else 'sad' if t<29.28 else 'tracking' if t<30.76 else 'neutral' if t<32.76 else 'sheepish' if t<34.1 else 'tracking'
 gaze=hold(t,[(19,.8,.65),(19.73,.7,.9),(19.95,-.3,.97),(20.17,-1,.3),(21.4,-.95,.6),(22,0,.95),(23.83,0,.95),(24.45,1,-.2),(25.41,.97,-.3),(26.16,.9,.65),(27.1,-.85,.93),(27.92,.52,.55),(29,1,.12),(30.42,.9,-.2),(30.72,-.5,.9),(31.52,.86,.92),(33.86,.96,.8),(35.1,1,.1)])
 p=authored_pose(t,'amin',ex,gaze,head,lean,shift,squat,feet)
 p.hip_roll=0;p.blink=blink(t,[19.86,21.37,22.48,23.12,24.69,26.11,28.23,30.6,31.62,33.61,35.42,37.45])
 # Both wrists have actual local palm offsets. Only the first edge is held at lift.
 left=hold(t,[(19,844,468),(19.6,877,506),(19.84,854,503),(20.28,849,488),(21.0,832,431),(21.16,832,431),(21.59,853,434),(21.93,857,436),(22.12,850,425),(22.39,838,420),(22.7,833,412),(22.98,833,416),(23.37,850,456),(23.99,866,499),(24.26,864,506),(24.56,845,485),(25.25,844,502),(26.4,882,492),(27.16,861,506),(28,823,466),(29.25,820,447),(29.91,844,502),(30.65,845,497),(31.12,832,438),(31.57,844,498),(32.28,819,442),(32.65,854,504),(33.13,905,550),(33.4,901,545),(34.08,942,534),(34.65,939,531),(35.31,851,493)])
 right=hold(t,[(19,963,497),(19.5,987,444),(19.93,961,474),(20.33,947,487),(21.06,938,483),(21.6,903,449),(21.87,936,432),(22.1,967,428),(22.4,977,414),(22.74,986,414),(23.02,985,422),(23.42,967,467),(23.95,950,501),(24.24,951,506),(24.66,979,486),(25.41,963,484),(26.71,1042,460),(27.52,1026,475),(28.19,1011,451),(29.19,1018,427),(29.88,973,493),(30.64,969,484),(31.1,1016,452),(31.57,966,495),(32.28,994,437),(32.65,977,496),(33.11,*KEY),(33.26,*KEY),(33.61,1013,523),(34.04,1023,510),(34.36,1026,544),(34.6,*HANDLE),(34.85,*HANDLE),(35.3,998,502)])
 p.grips={'left':left,'right':right};p.kinds={'left':'grip' if t<19.6 or 20.9<t<24.35 else 'open','right':'grip' if 21.43<t<24.35 or t>32.9 else 'open'}
 p.wrist={'left':-60*reach+145*tuck,'right':-148*tuck-38*pack}
 receipt={'t':t,'shirt':'folded' if t<21.08 else 'held' if t<21.6 else 'spread' if t<22.3 else 'overhead' if t<23.44 else 'settling' if t<24.24 else 'worn','keys':'floor' if t<33.13 else 'hand' if t<34.36 else 'bag'}
 if t>=35.3:
  w=walking(t,35.3,38.1,((908,605,344),(1125,571,318)))
  x,g,h=w['x'],w['g'],w['h'];phase=w['arm_phase'];p.feet=w['feet']
  for j,side in enumerate(['left','right']):
   u=e(t,35.3+.35*j+.028,35.3+.35*j+.322)
   v=p.feet[side];p.feet[side]=(v[0]+(1-u)*(-18.28 if not j else 16.78),v[1]+.02*(1-u))
  p.lean=w['lean'];p.squat=w['squat']-.027;p.shift=w['shift']
  p.grips={'right':(x+h*.243,g-h*.31+phase*h*.017),'left':(x-h*.18,g-h*.345-phase*h*.06)};receipt['gait']=w
 r=composite_actor(im,'amin',x,g,h,p,False,dress_cinema)
 L,R=r['grips']['left'],r['grips']['right'];N=r['neck']
 receipt.update(grips=r['grips'],neck=N,ankles=r['ankles'],target=p.grips)
 if t<19.59:
  stamp(im,phone_art(False,round(8+22*phone),.17,True),(L[0],L[1]-12+14*phone));restamp(im,r,'left')
 if 21.08<=t<21.6:
  u=e(t,21.08,21.59);a=pair((L[0]-80,L[1]-6),L,u);b=pair(L,R,u)
  curvecloth(im,a,b,34+16*u,fold=1);restamp(im,r,'left')
 if 21.6<=t<24.24:
  thread=e(t,22.81,23.66);s=e(t,23.34,23.98)
  # The leading seam travels past the head, then the collar reveals
  # the eyes first and the chin last. Hands remain on the gathered sides.
  collar=hold(t,[(21.6,442),(22,429),(22.25,392),(22.5,344),(22.68,307),(22.92,371),(23.26,409),(23.51,438),(24.24,439)])[0]
  lower=hold(t,[(21.6,489),(22,501),(22.35,484),(22.6,486),(22.92,482),(23.38,496),(23.94,515),(24.24,514)])[0]
  B=e(t,22.22,22.55)*(1-e(t,23.09,23.42))
  width=max(31,R[0]-L[0]+18*B)
  mid=(L[0]+R[0])/2;slant=(R[1]-L[1])*.55
  a=(mid-width/2,collar-slant*.5);b=(mid+width/2,collar+slant*.5)
  curvecloth(im,a,b,lower-collar,fold=1-e(t,21.64,22.25),neck=B,thread=thread,fade=1-e(t,23.64,24.17))
  for side in ['right','left']:bridge(im,r,side,None)
 # Leather lip in front of the entering sock. This is part of the same
 # shoe and never translates before the heel has actually landed.
 for side,q,u in [('left',LEFT,lstep),('right',RIGHT,max(mistake*.91,rstep))]:
  if .78<u<1:
   cut=slipper(side).copy();cut.paste((0,0,0,0),(0,0,148,33))
   P._place(im,P._warp(cut,[103 if side=='left' else 45,34],.228,0,False),q)
 if 33.13<=t<34.36:
  ring(im,R,10+22*math.sin((t-33.13)*6));restamp(im,r,'right')
 if t>=34.75:
  bag(im,R,65*h/344,5*math.sin(8*(t-34.75)));restamp(im,r,'right')
 # Foreground chair passes in front of shins and satchel as he exits.
 if t>=35.3 and x>978:im.alpha_composite(CHAIR)
 if t<20.4:return cam(im,908,438,1.9),receipt
 if t<24.72:return cam(im,888,414,2.21),receipt
 if t<30.65:return cam(im,937,411,1.97),receipt
 if t<32.67:return cam(im,941,534,3.47),receipt
 if t<35.33:return cam(im,955,463,1.88),receipt
 return cam(im,957,415,1.32),receipt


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
 # Remain beside the chair until the cut to the hall.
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
 seated=.135*e(t,39.62,40.22)*(1-e(t,81.96,82.44))
 # Prepared food placed through purposeful action; tea cup lifted to the
 # visible mouth region and replaced with explicit registered grip.
 bite_u=e(t,60.95,61.6)*(1-e(t,62.0,62.55))
 tea_u=e(t,62.7,63.5)*(1-e(t,64.7,65.25))
 aa=(ax+51+23*talk_a,ag-112-43*talk_a);ap=(ax-48,ag-116)
 # Tableware is within reach of the actual seated shoulder.
 if walkinfo:
  ph=walkinfo['arm_phase'];aa=(ax+ah*.15,ag-ah*.32+ah*.05*ph);ap=(ax-ah*.15,ag-ah*.34-ah*.05*ph)
 def window(a,b,c,d):return e(t,a,b)*(1-e(t,c,d))
 agp={};ak={};sw={};rh=None
 if 60.5<=t<66.1:
  rest=(439,568)
  rh=hold(t,[(60.5,*rest),(61,484,528),(61.55,400,492),(61.97,399,492),(62.35,458,517),(62.72,482,509),(63.49,403,494),(64.7,403,494),(65.25,482,509),(65.53,458,523),(66.1,*rest)])
  agp['right']=rh;ak['right']='grip';sw['right']=130*max(bite_u,tea_u)
 offer=e(t,75.65,77.38)
 bp=(sx-67-23*talk_s,sg-113-47*talk_s)
 if 58.8<t<60.7:bp=hold(t,[(58.8,820,530),(59.25,818,487),(60.24,755,513),(60.7,820,530)])
 if 75.35<t<78.45:bp=hold(t,[(75.35,820,530),(75.76,811,478),(76.32,792,493),(77.35,752,513),(78.45,827,541)])
 handover=window(78.32,78.99,79.33,79.75)
 if 78.32<=t<80.77:
  agp['right']=hold(t,[(78.32,440,566),(78.95,493,513),(79.21,493,513),(79.82,390,510),(80.42,446,547),(80.77,430,566)])
  ak['right']='grip';sw['right']=90*window(79.1,79.7,79.93,80.4)
 if t<39.8:
  agp['right']=pair((ax-76,ag-107),(305,567),e(t,39.22,39.78));ak['right']='grip'
 if 79.34<=t<83.7:
  agp['left']=hold(t,[(79.34,322,565),(79.84,390,510),(80.42,311,565),(81.05,303,579),(81.66,310,514),(82.01,277,501),(82.29,290,526),(82.63,269,441),(82.82,282,434),(83.32,300,550),(83.51,305,567),(83.69,293,537)])
  ak['left']='grip';sw['left']=150*window(82.28,82.61,82.83,83.3)
 if t>=83.7:
  agp['left']=(ax-ah*.209,ag-ah*.303);ak['left']='grip'
 bow=window(82.5,83.16,83.28,83.67)
 if 80.17<t<83.48:ae='tracking' if t<82.97 else 'wince'
 if t>=83.7 and sp!='amin':ae='tracking'
 if t>=84.0:se='tracking' if t<87.5 else 'happy'
 if t>=83.7:aa=(ax+55,ag-110-34*window(84.32,84.91,86.35,87))

 # Place mother nearer to real tabletop using anchored hand.
 sr=composite_actor(im,'souad',sx,sg,sh,P.Pose(expr=se,gaze=((.78 if t<83.7 else -.85),.18 if 75<t<80 else -.05),head=-4-5*talk_s,lean=-4*talk_s,shift=-.008*talk_s,blink=blink(t,[38.7,42.2,49.6,54.9,61.2,65.8,70.5,74.6,81.3,87.6,91.6]),mouth=mi if sp=='souad' else 0,hands={'right':bp},kinds={'right':'grip' if 59<t<60.7 or 75.5<t<79.7 else 'open'},elbows={'right':(-.8,.65)}),True)
 ar=composite_actor(im,'amin',ax,ag,ah,P.Pose(expr=ae,gaze=((-1 if t>=83.7 or 79.7<t<83.4 else .65),.65 if tea_u or 78.65<t<82.33 else -.88 if 82.4<t<83.35 else -.06),head=5*tea_u-4*talk_a-10*bow,lean=walkinfo['lean'] if walkinfo else 4*talk_a-3*tea_u+9*handover-4*bow,shift=walkinfo['shift'] if walkinfo else .012*talk_a+.024*handover,squat=(walkinfo['squat']+(.018 if t>=92 else 0)) if walkinfo else seated,blink=blink(t,[39.3,41.5,45.7,48.3,53.5,56.8,60.8,63.9,67.1,72.3,77.0,80.1,86.9,90.5]),mouth=mi if sp=='amin' else 0,hands={'right':aa,'left':ap},grips=agp,kinds=ak,wrist=sw,feet=af,elbows={'right':(.75,.7),'left':(-.8,.6)}),t<39.8)
 # Table artwork in front of resting bodies, while visible hands come forward.
 im.alpha_composite(TABLE)
 if t>=59.8:
  item(im,'bread',(496,541),66);item(im,'oil',(610,540),65)
  if 61.0<t<61.95:
   k=ar['grips']['right'];item(im,'bread',(k[0]-3,k[1]-9),20);bridge(im,ar,'right',None,s=ah/1030)
 if 59.0<=t<60.7:
  k=sr['grips']['right'];item(im,'teapot',(k[0]-11,k[1]-13),74);restamp(im,sr,'right')
 elif t>=60.7:item(im,'teapot',(750,505),75)
 if t>=60.7:
  k=ar['grips']['right'] if 62.72<=t<65.25 else (482,509)
  item(im,'tea',(k[0]-6,k[1]-6),33,19*tea_u);steam(im,k[0]-6,k[1]-29,t,.66)
  if 62.45<t<65.67:bridge(im,ar,'right',None,s=ah/1030)
 if 75.5<t<77.38:
  k=sr['grips']['right'];item(im,'foodbag',(k[0]-12,k[1]+9),52);restamp(im,sr,'right')
 elif 77.38<=t<79.08:
  u=clamp((t-77.38)/1.65);item(im,'foodbag',(lp(749,491,1-(1-u)**2),521),52,-4*math.sin(math.pi*u))
  if t>78.76:bridge(im,ar,'right',None,s=ah/1030)
 elif 79.08<=t<80.56:
  side='left' if t>=79.84 else 'right';k=ar['grips'][side]
  item(im,'foodbag',(k[0],k[1]+6),52-16*e(t,80.19,80.55));bridge(im,ar,side,None,s=ah/1030)
 if t<39.8:handle=ar['grips']['right']
 elif t<83.5:handle=(305,567)
 else:handle=ar['grips']['left']
 bag(im,handle,65*ah/348)
 if t<39.8:restamp(im,ar,'right')
 elif t>=83.4 or 80.05<t<81.33:restamp(im,ar,'left')
 # One cap sits on the chair back. Its only free interval is an intentional
 # short ballistic toss, launched from the thumb and settled on a bowed head.
 if t<81.66:cap_stamp(im,(302,503),81,-10)
 elif t<82.67:
  k=ar['grips']['left'];cap_stamp(im,(k[0]-8,k[1]-11),82+12*e(t,82,82.67),-10+39*e(t,82.24,82.67));restamp(im,ar,'left')
 elif t<83.42:
  u=clamp((t-82.67)/.64);angle=-14*bow
  dest=np.array(ar['neck'])+P._rot(np.array([-77,-414])*ah/1030,angle)
  pos=np.array(pair((262,430),dest,u));pos[1]-=4*91*u*(1-u)
  layer=P._warp(CAP_ART,[166,97],lp(94/332,ah/1030,u),lp(-29,angle,u),False)
  P._place(im,layer,pos)
 if t>=91.8:im.alpha_composite(DOOR)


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
 elif t<83.7:box=(78,182,844,612.875);shot='chair, cap and departure'
 elif t<92:box=(555,230,1280,637.8125);shot='farewell at door'
 else:box=(484,205,1280,652.75);shot='exit toward stairs'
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
  if pre or f%24==0:print(f,r.get('shot','dressing'),flush=True)
 (path/f'receipt-{seq[0]}-{seq[-1]}.json').write_text(json.dumps(rec,indent=2))
