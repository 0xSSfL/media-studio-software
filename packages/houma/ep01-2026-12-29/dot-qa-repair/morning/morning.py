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
  d.text((75,48),'LUNDI',anchor='mm',font=ImageFont.truetype(FONT,23),fill=(255,238,193))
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
# Pocket travels with the torso, also underneath the day shirt.
pocket=Image.new('RGBA',SLEEP.size);d=ImageDraw.Draw(pocket)
d.polygon([(38,265),(134,265),(131,309),(94,324),(57,307)],fill='#ab9582',outline='#725948',width=4)
d.line([(43,273),(132,273)],fill='#d8c2a8',width=5)
d.line([(38,265),(134,265)],fill='#503a2f',width=6)
pocket.putalpha(ImageChops.multiply(pocket.getchannel('A'),SLEEP.getchannel('A')))
SLEEP.alpha_composite(pocket)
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
 if n=='amin' and (35.61<DRAW_T<38.1 or 91.65<DRAW_T):return turned(n,e,gx,gy,b,m,sc,ang,flip)
 if n=='amin' and 26.1<DRAW_T<27.55:
  d=duck(DRAW_T);fn=old_xhead if CAP_ON else lambda n,*args:bare_stamp(*args)
  tile,(dx,dy)=fn(n,e,gx,gy,b,m,round(sc*(1-.16*d),4),ang,flip)
  return tile,(dx,dy+24*d)
 if n=='amin' and 22.19<DRAW_T<22.98:
  # Short squash into the open collar followed by a spring back.
  dip=globals()['e'](DRAW_T,22.19,22.51)*(1-globals()['e'](DRAW_T,22.55,22.92));pop=globals()['e'](DRAW_T,22.59,22.81)*(1-globals()['e'](DRAW_T,22.81,22.98))
  tile,piv=bare_stamp(e,gx,gy,b,m,round(sc*(1-.28*dip+.036*pop),4),ang,flip)
  if 22.38<DRAW_T<22.71:
   tile=tile.copy();tile.paste((0,0,0,0),(0,round(-piv[1]-21*dip),tile.width,tile.height))
  return tile,piv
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
 global DRAW_T
 DRAW_T=t
 CAP_ON=t>=26.91;NIGHT=t<24.06;SHOE_LEFT=t>=31.45;SHOE_RIGHT=t>=32.65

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
def chairshirt(im):
 # Backrest runs from (1032,440) to (1095,486). The back panel folds over it.
 drop(im,(1060,505),40,11,99)
 curvecloth(im,(1021,437),(1086,466),58,fold=.65)
def cover(im,t,edge):
 # Re-drape the painted throw in bed space. Knees rise before the hem is pushed aside.
 x,y=edge; lift=e(t,1.32,1.95)*(1-e(t,2.06,2.97))+e(t,4.37,5.19)*(1-e(t,5.68,6.54))
 v=e(t,6.08,7.84)
 lo=round(x)-16;w=592-lo;xx=np.arange(w)+lo
 u=np.clip((xx-x)/(583-x),0,1)
 def bump(center,r):return np.exp(-((xx-center)/r)**2)
 top=y+12*u+5*np.sin(14*u)-(16+27*lift)*(1-v)*bump(390,30)-18*(1-v)*bump(436,17)-18*v*bump(475,24)
 bottom=503+14*np.sin(u*3.2)-7*u+8*v
 yy=np.arange(315,539)[:,None];f=(yy-top)/(bottom-top)
 a=xx-x-13*f**2+6*np.sin(6*f)-np.clip((f-.85)*7,0,1)**2*11
 uv=np.clip(f,0,1)
 tex=QUILT[(uv*104).astype(int),np.clip((u*214+3*np.sin(uv*5)).astype(int),0,214)]
 shade=.95+.23*np.exp(-((f-.065)/.07)**2)-.21*uv+.17*np.sin(18*u+2*f)+.13*np.cos(36*u+3*f)
 shade+=.28*np.exp(-((a-5)/3)**2)-.25*np.exp(-((a-13)/4)**2)
 rgb=np.clip(tex*shade[:,:,None],0,255).astype('uint8')
 rgb[((f>.78)&(f<.81))|((f>.844)&(f<.855))]=[164,110,61]
 m=np.clip(np.minimum.reduce([a,f*98,(1-f)*98])+.5,0,1)*np.clip((581-xx)/61,0,1)
 layer=Image.fromarray(np.dstack([rgb,(255*m).astype('uint8')]))
 im.alpha_composite(layer,(lo,315))
QUILT=np.array(bed.crop((550,404,765,509)).convert('RGB'))
def hip_leg(im,side,a,b,c,seat,angle):
 at=P.R.attach('amin');A=np.array(a);B=np.array(b);C=np.array(c)
 pen=ImageDraw.Draw(im)
 pen.line([tuple(seat),tuple(A),tuple(B),tuple(C)],fill='#412415',width=4,joint='curve')
 for k,one,two,start,end in [('upper','hip','knee',A,B),('lower','knee','ankle',B,C)]:
  v=np.array(at[two+'_'+side])-at[one+'_'+side];d=end-start
  P._p(im,'amin','leg-'+side+'-'+k,start,round(np.linalg.norm(d)/np.linalg.norm(v),4),P._diff(v,d),False)
 P._p(im,'amin','foot-'+side,C,.334,angle,False)
def stride(t):
 # Ten alternating steps, each foot stays in world space through stance.
 p=clamp((t-16.58)/3.17)*10
 def station(i):
  q=i/10
  return 317+591*(q-math.sin(2*math.pi*q)*.044)
 def hit(i,j):
  if i<=0:return (293+48*j,597)
  if i>=9:return (891+34*j,597)
  return station(i+.51)+4*(2*j-1),597+19*math.sin(i*.31)**2+13*e(i,6,8)
 feet=[]
 for j in range(2):
  i=math.floor((p-j)/2)*2+j;u=clamp(p-i)
  a,b=hit(i,j),hit(i+2,j)
  if i<0:a=b=hit(0,j)
  # Land left on odd strikes, right on even ones.
  if i>=0:a=hit(i-1,j) if i else hit(0,j);b=hit(i+1,j)
  x,y=pair(a,b,u*u*(3-2*u));lift=math.sin(math.pi*u)
  feet.append((x,y-lift*31,lift))
 sx=station(p)
 turn=e(p,0,1.05)*(1-e(p,8.68,10))
 height=max(y-math.sqrt(max(40,85**2-(x-sx-(2*j-1)*(28-23*turn))**2)) for j,(x,y,_) in enumerate(feet))
 return sx,max(515,height+1.5+4*math.sin(p*math.pi)**2),feet,turn,p
def bedroom(t):
 im=bed_dressed.copy();chairshirt(im);floorprops(im,t)
 h=344;s=h/1030;rise=e(t,6.07,8.4);sweep=e(t,6.13,7.83)
 lean=e(t,10.52,11.32)*(1-e(t,11.56,12.33))
 kick=e(t,4.4,5.14)*(1-e(t,5.69,6.47));breath=math.sin(t*2.51)
 start=e(t,15.45,15.89);stand=e(t,16.12,16.58);run=t>=16.58
 x,y,rot,hd=hold(t,[(0,353,435,-78,-65),(1.61,353,435,-78,-65),(2.95,338,438,-78,-58),(3.28,338,438,-78,-58),(4.13,351,435,-79,-64),(5.3,351,431,-74,-55),(6.01,351,435,-75,-60),(6.67,349,444,-43,-34),(7.4,341,460,-10,-9),(8.16,317,491,6,7),(8.76,309,494,-4,0),(9.5,309,494,-7,-8),(10.4,309,494,0,2),(11.34,285,493,-16,-19),(11.52,285,493,-16,-19),(12.39,311,494,2,-4),(13.35,312,494,-4,-9),(14.48,313,493,1,3),(15.38,313,493,1,3),(15.66,309,482,-10,-12),(15.98,324,516,6,2),(16.17,329,541,19,13),(16.58,317,515,8,7)])
 phase=turn=0
 if run:
  x,y,feet,turn,p=stride(t);phase=math.sin((p-.5)*math.pi)*turn
  rot=8+4*turn-8*e(p,8.7,10);hd=7+3*turn+2*phase
 else:y+=1.6*breath*(1-e(t,14.3,15.5))
 hip=np.array([x,y]);neck=hip-P._rot((-.42,77.32),rot)
 edge=(284+4*breath*(1-sweep)+177*sweep,389-3*breath*(1-sweep)-15*math.sin(math.pi*sweep)+11*sweep)
 shadow(im,(150+147*rise,406+60*rise,454-63*rise,481+32*rise),round(78*(1-stand)))
 if t>7.4:drop(im,(x,605+(y-515)*.38 if run else 605),75,9,67)
 cel=Image.new('RGBA',(W,H));legs={}
 for j in [1,0]:
  side=['left','right'][j];sg=2*j-1
  a=hip+P._rot((sg*(28-23*turn),0),-72*(1-e(t,6.36,8.11)))
  seat=hip+P._rot((sg*18,-17),rot)
  if not run:
   u=t+(j-.5)*.37
   kx,ky,cx,cy,ang=hold(u,[(0,396,435-24*sg,437,435-26*sg,-69*sg),(5.4,396,420-24*sg,432,434-26*sg,-65*sg),(6.46,395,431-21*sg,437,439-26*sg,-57*sg),(7.15,380+sg*17,454-12*sg,422+sg*17,468-12*sg,-44*sg),(7.58,349+sg*32,488,378+sg*37,521,-23*sg),(8.28,321+sg*44,515,319+sg*44,556,6*sg),(8.84,308+sg*43,521,303+sg*44,563,2*sg)])
   k=np.array([kx,ky]);c=np.array([cx,cy])
   if u>=8.28:
    swing=(6+10*kick)*math.sin((t-8.1)*4+j*2)*math.exp(-(t-8.5)*.18)
    k=pair(k,(x+sg*43,y+25),e(u,8.28,8.85))
    c=pair(c,(x+sg*41+swing,y+68-.08*swing**2),e(u,8.28,8.85))
    plant=e(t,15.67+.13*j,15.96+.15*j)
    c=pair(c,(293+48*j,597),plant)
    k=pair(k,(317+sg*53,563),plant);k=pair(k,(317+sg*37,555),stand);ang*=1-plant
  else:
   cx,cy,lift=feet[j];c=(cx,cy);ang=(21*math.sin(math.pi*p))*lift
   d=np.array(c)-a;norm=np.linalg.norm(d);mid=(a+c)*.5
   k=mid+np.array([d[1],-d[0]])/norm*math.sqrt(max(0,42.6**2-(norm*.5)**2))*lp(sg,1,turn)
  if c[1]>575:drop(im,(c[0]+5*sg,c[1]+8),15,4,round(147*e(c[1],575,595)))
  hip_leg(cel,side,a,k,c,seat,ang);legs[side]=[tuple(map(float,a)),tuple(map(float,k)),tuple(map(float,c))]
 torso_stamp(cel,neck,s,rot,True)
 for sg in [-1,1]:
  ImageDraw.Draw(cel).line([tuple(neck+P._rot((i*sg,4),rot)) for i in (41,54)],fill='#412415',width=4)
 if run:cover(im,t,edge)
 im.alpha_composite(cel)
 if t<11.42:table_phone(im,t<3.2)
 lt=hold(t,[(0,255,510),(1.6,255,510),(2.79,212,457),(3.09,204,463),(3.27,204,463),(3.96,247,502),(4.45,247,502),(5.17,214,464),(5.72,214,464),(6.5,255,495),(7.42,286,484),(8.74,246,478),(9.75,221,401),(10.4,237,456),(11.29,204,469),(11.52,204,469),(12.38,234,386),(13.11,230,398),(13.94,244,374),(14.4,244,371),(15.45,244,371),(15.7,204,399),(16.19,239,471),(16.58,255,452)])
 rt=hold(t,[(0,298,391),(4.52,298,391),(5.1,352,347),(5.53,352,347),(6.1,285,390),(7.56,438,396),(7.9,426,457),(8.53,383,475),(9.68,425,422),(10.42,375,476),(11.45,360,472),(12.53,386,465),(13.21,347,371),(13.5,349,374),(14.2,384,467),(15.42,384,467),(15.77,414,397),(16.12,394,492),(16.34,394,492),(16.58,400,492)])
 if 6.11<t<7.86:rt=pair((edge[0]+4,edge[1]+2),(425,457),e(t,7.58,7.86))
 if run:
  lt=(x-62+23*phase,y-63+16*e(p,9,10)-12*phase)
  rt=(x+73-18*phase-18*e(p,9,10),y-23+8*phase)
 pick=e(t,11.42,12.17)
 arm=Image.new('RGBA',(W,H));arm2=Image.new('RGBA',(W,H))
 c=arm_draw(arm,neck,s,rot,'left',lt,-32+83*pick+97*e(t,2.25,3.05)*(1-e(t,3.25,3.82)),'grip' if t>=11.28 else 'open')
 cr=arm_draw(arm2,neck,s,rot,'right',rt,40*kick,'grip' if 5.96<t<7.64 else 'open')
 im.alpha_composite(arm2)
 if not run:cover(im,t,edge)
 ex='sad' if t<4.47 else 'neutral' if t<8.81 else 'tracking' if t<15.46 else 'shocked' if t<18.89 else 'tracking'
 b=8 if t<4.49 else round(8*blink(t,[5.68,7.46,8.82,10.52,13.8,15.18,16.14,17.88,19.37]))
 cue=active(t);m=round(energy(t)*8) if cue and cue['speaker']=='amin' else 0
 P._place(im,P._xhead('amin',ex,-8 if t<15.74 else 11,7 if t<15.49 or t>19 else 1,b,m,s,round(hd,1),False),neck)
 if 5.94<t<7.88 or 12.88<t<13.84:im.alpha_composite(arm2)
 if t>=11.42:table_phone(im,False,pick,c)
 im.alpha_composite(arm)
 if 14.05<t<15.83:
  # A brief graphic echo of the digits, keeping his feet on screen.
  f=e(t,14.05,14.3)*(1-e(t,15.49,15.83))
  if f>.12:
   tile=Image.new('RGBA',(184,107));d=ImageDraw.Draw(tile);d.rounded_rectangle((1,1,182,92),20,fill='#173639',outline='#ffe6b5',width=3);d.text((92,21),'LUNDI',anchor='mm',font=ImageFont.truetype(FONT,26),fill='#ffe6b5');d.text((92,56),'08:15',anchor='mm',font=ImageFont.truetype(FONT,49),fill='#fff2cc');d.polygon([(29,89),(13,106),(55,89)],fill='#173639')
   stamp(im,tile.resize((round(157*f),round(92*f)),Image.Resampling.LANCZOS),(510,282))
 cx,cy,z=hold(t,[(0,640,360,1),(1,640,360,1),(2.7,350,411,1.82),(5.7,350,411,1.82),(8.33,373,398,1.68),(13.28,371,391,1.72),(15.62,371,391,1.72),(16.9,477,395,1.35),(17.76,666,402,1.32),(19.74,908,432,1.78)])
 return cam(im,cx,cy,z),dict(shot='bed to chair',hip=tuple(map(float,hip)),legs=legs,neck=tuple(neck),phone_wrist=c,phone_held=t>=11.42,alarm=t<3.2,bracing_hand=cr)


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
 if n=='amin' and k=='torso' and 22.52<DRAW_T<24.06:
  cutoff=round(115+235*globals()['e'](DRAW_T,22.52,24.06))
  day=P._part('amin','torso')[0].convert('RGBA');panel=SLEEP.copy()
  panel.paste(day.crop((0,0,day.width,cutoff)),(0,0))
  return P._warp(panel,P.R.PARTS[n,k]['pivot_px'],sc,ang,flip)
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
# Use the registered cap and remove leftover skin and eyebrow pixels in the source crop.
def isolate():
 art=np.asarray(P.R.part_img('amin','head-neutral')).copy()
 yy,xx=np.indices(art.shape[:2])
 keep=((xx<350)&(yy<201-.288*xx))|((xx<92)&(yy<213-.43*xx))
 art[:,:,3]*=(keep&(art[:,:,1]<111)).astype('uint8')
 tile=Image.fromarray(art);return tile
HAT=isolate()
BILL=np.array([47.,175.]);CROWN=np.array([293.,105.]);HEADPIN=np.array([254.,521.])
POST=(1037.,447.)
def duck(t):return e(t,26.1,26.68)*(1-e(t,27.04,27.55))
def hat_on_post(im,t):
 # One cap stays registered to the chair post. The shirt completely covers
 # it in the accepted incoming angle. As the right hand lifts the garment
 # toward screen-left, its receding edge reveals the stationary cap from
 # right to left; no opacity fade or translation of the prop.
 reveal=e(t,21.08,21.50)
 if reveal<=0:return
 cap=Image.new('RGBA',(W,H))
 drop(cap,(1050,462),23,9,144)
 P._place(cap,P._warp(HAT,CROWN,.26,-48,False),POST)
 if reveal<1:
  a=cap.getchannel('A'); bbox=a.getbbox()
  edge=bbox[2]-(bbox[2]-bbox[0])*reveal
  xx=np.arange(W); mask=np.broadcast_to(np.clip((xx-edge+.5)*255,0,255).astype('uint8'),(H,W))
  cap.putalpha(Image.fromarray((np.asarray(a).astype('uint16')*mask.astype('uint16')//255).astype('uint8')))
 im.alpha_composite(cap)
def fitting(t,p):
 # Right thumb pinches the crown. Left thumb takes the bill before the right
 # hand lets go. Bow into the cap, then release the brim and look down for keys.
 pick=e(t,24.58,25.25)*(1-e(t,25.42,26.01))
 d=duck(t);p.lean=13*pick;p.shift=.036*pick;p.squat=.009+.016*pick+.047*d
 p.head=hold(t,[(24.57,3),(25.29,0),(25.95,6),(26.45,0),(26.77,-3),(27.12,-3),(27.68,-2)])[0]
 p.gaze=hold(t,[(24.56,1,.2),(25.21,1,.54),(25.9,.15,.98),(26.33,-.74,.7),(26.64,-.84,-.8),(27.15,-.9,-.3),(27.58,-.77,.92)])
 p.expr='tracking' if t<26.61 or t>=27.09 else 'wince'
 p.blink=blink(t,[25.82,26.68,27.22])
 # The live head socket and cap use identical local coordinates.
 sc=344/1030
 pivot=np.array((908-.418+344*p.shift,605-278.5*sc+344*p.squat))
 neck=pivot+P._rot((.418,-231.5*sc),p.lean)
 s=sc*(1-.16*d);a=p.lean+p.head
 dest=neck+[0,24*d]+P._rot((BILL-HEADPIN)*s,a)
 x,y,k,ang=hold(t,[(24.58,*POST,.26,-48),(25.36,*POST,.26,-48),(25.65,1002,403,.28,-28),(25.99,934,438,.30,6),(26.17,934,438,.30,6)])
 R=np.array([x,y]);L=R+P._rot((BILL-CROWN)*k,ang)
 if t<25.25:R=pair((979,486),POST,e(t,24.58,25.25))
 if t<25.98:L=hold(t,[(24.56,845,485),(25.33,873,506),(25.64,853,487),(25.98,858.4,451.2)])
 if t>=26.16:
  u=e(t,26.16,26.83)
  k=lp(.30,s,u);ang=lp(6,a,u)-7*math.sin(math.pi*u)
  L=np.array(pair(L,dest,u))+[-21*math.sin(math.pi*u),-7*math.sin(math.pi*u)]
  R=hold(t,[(26.16,934,438),(26.39,975,431),(26.9,983,490),(27.4,1002,467),(27.68,1020,464)])
  if t>=27.03:L=pair(L,(826,477),e(t,27.03,27.54))
 p.wrist={'left':hold(t,[(24.58,0),(25.82,6),(26.17,25),(26.65,159),(27.04,166),(27.64,27)])[0],'right':hold(t,[(24.58,0),(25.16,-80),(25.46,-79),(25.99,67),(26.18,67),(26.64,-4),(27.66,-61)])[0]}
 p.kinds={'left':'grip' if 25.87<t<27.24 else 'open','right':'grip' if 25.16<t<26.32 else 'open'}
 p.grips={'left':tuple(L),'right':tuple(R)}
 return k,ang,tuple(dest)
def hat_handoff(im,r,t,plan,receipt):
 k,ang,dest=plan
 l,rh=r['grips']['left'],r['grips']['right']
 if 25.33<=t<26.17:
  P._place(im,P._warp(HAT,CROWN,k,ang,False),rh)
  receipt.update(hat='right',bill_error=math.dist(l,rh+P._rot((BILL-CROWN)*k,ang)))
 elif 26.17<=t<26.91:
  P._place(im,P._warp(HAT,BILL,k,ang,False),l)
  receipt.update(hat='left',registration=math.dist(l,dest))
 if 25.08<=t<26.31:bridge(im,r,'right',None)
 if 25.89<=t<27.43:bridge(im,r,'left',None)


def dressing(t):
 im=dress_cinema.start();x,g,h=908,605,344
 floorprops(im,t)
 cover(im,8.5,(461,400))
 if t<25.33:hat_on_post(im,t)
 if t<21.08:chairshirt(im)
 if t<21.08:
  # Handset travels in with him. He slips it into the front pocket.
  phone=e(t,19.75,20.27)
 def pulse(a,b,c,d):return e(t,a,b)*(1-e(t,c,d))
 mistake=pulse(19.82,20.12,20.19,20.55)
 reach=pulse(20.29,21.03,21.21,21.96)
 tuck=pulse(22.02,22.48,22.59,23.03)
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
 shift=-.047*mistake+.035*reach+.043*load+.023*stoop+.05*pack+.023*search
 squat=.009+.012*mistake+.018*reach+.047*tuck+.012*search+.008*(lsin+rsin)+.146*stoop+.046*pack
 lean=-5*mistake+11*reach+3*tuck+9*search+4*load+40*stoop+18*pack
 head=hold(t,[(19,7),(19.55,13),(19.9,3),(20.22,12),(20.7,-4),(21.1,-3),(21.9,2),(22.42,-6),(22.8,4),(23.38,8),(24.45,2),(25.1,12),(25.87,-5),(27.3,5),(28.05,-8),(29.25,2),(30.36,-5),(30.76,8),(31.52,-8),(32.46,10),(33.17,-23),(34,0),(35.3,1)])[0]
 ex='shocked' if t<19.4 else 'tracking' if t<19.82 else 'wince' if t<20.37 else 'tracking' if t<22.12 else 'wince' if t<23.22 else 'sheepish' if t<24.4 else 'tracking' if t<27.1 else 'sad' if t<29.28 else 'tracking' if t<30.76 else 'neutral' if t<32.76 else 'sheepish' if t<34.1 else 'tracking'
 gaze=hold(t,[(19,.8,.65),(19.73,.7,.9),(19.95,-.3,.97),(20.17,-1,.3),(21.4,-.95,.6),(22,0,.95),(23.83,0,.95),(24.45,1,-.2),(25.41,.97,-.3),(26.16,.9,.65),(27.1,-.85,.93),(27.92,.52,.55),(29,1,.12),(30.42,.9,-.2),(30.72,-.5,.9),(31.52,.86,.92),(33.86,.96,.8),(35.1,1,.1)])
 p=authored_pose(t,'amin',ex,gaze,head,lean,shift,squat,feet)
 p.hip_roll=0;p.blink=blink(t,[19.86,21.37,22.48,23.12,24.69,26.11,28.23,30.6,31.62,33.61,35.42,37.45])
 # Both wrists have actual local palm offsets. Only the first edge is held at lift.
 left=hold(t,[(19,844,468),(19.6,877,506),(19.84,854,503),(20.28,849,488),(21.0,832,431),(21.16,832,431),(21.59,853,434),(21.93,857,436),(22.12,850,425),(22.39,838,420),(22.7,833,412),(22.98,833,416),(23.37,850,456),(23.99,866,499),(24.26,864,506),(24.56,845,485),(25.25,844,502),(26.4,882,492),(27.16,861,506),(28,823,466),(29.25,820,447),(29.91,844,502),(30.65,845,497),(31.12,832,438),(31.57,844,498),(32.28,819,442),(32.65,854,504),(33.13,905,550),(33.4,901,545),(34.08,942,534),(34.65,939,531),(35.31,851,493)])
 right=hold(t,[(19,963,497),(19.5,987,444),(19.93,961,474),(20.33,947,487),(21.06,938,483),(21.6,903,449),(21.87,936,432),(22.1,967,428),(22.4,977,414),(22.74,986,414),(23.02,985,422),(23.42,967,467),(23.95,950,501),(24.24,951,506),(24.66,979,486),(25.41,963,484),(26.71,1042,460),(27.52,1026,475),(28.19,1011,451),(29.19,1018,427),(29.88,973,493),(30.64,969,484),(31.1,1016,452),(31.57,966,495),(32.28,994,437),(32.65,977,496),(33.11,*KEY),(33.26,*KEY),(33.61,1013,523),(34.04,1023,510),(34.36,1026,544),(34.6,*HANDLE),(34.85,*HANDLE),(35.3,998,502)])
 if t<24.56:
  left=hold(t,[(19.75,838,475),(20.23,876,502),(20.41,870,498),(20.79,881,493),(21.18,907,467),(21.57,900,449),(21.91,865,441),(22.17,848,426),(22.49,838,405),(22.66,841,412),(22.93,858,443),(23.4,857,470),(23.98,866,506),(24.22,864,508),(24.56,845,485)])
  right=hold(t,[(19.75,963,501),(20.13,987,445),(20.43,973,476),(20.98,1021,437),(21.12,1021,437),(21.33,977,409),(21.55,901,449),(21.91,951,440),(22.17,968,430),(22.49,985,409),(22.66,979,417),(22.98,958,444),(23.28,962,478),(23.83,952,495),(24.22,951,505),(24.56,979,486)])
  if 21.31<=t<21.91:right=hold(t,[(21.31,979,410),(21.54,967,433),(21.91,951,440)])
  p.gaze=hold(t,[(19.75,.9,.94),(20.18,.7,.94),(20.4,1,.28),(21.11,.98,.36),(21.67,.09,.98),(22.66,0,.96),(23.12,.7,.4),(23.95,0,1),(24.55,1,-.2)])
 p.grips={'left':left,'right':right};p.kinds={'left':'grip' if t<20.29 or 21.48<t<24.35 else 'open','right':'grip' if 20.9<t<24.35 or t>32.9 else 'open'}
 p.wrist={'left':-36*reach+145*tuck+51*(1-e(t,19.75,20.22)),'right':-148*tuck-38*pack-63*reach}
 receipt={'t':t,'shirt':'chair' if t<21.08 else 'held' if t<21.6 else 'spread' if t<22.3 else 'collar' if t<22.92 else 'settling' if t<24.24 else 'worn','keys':'floor' if t<33.13 else 'hand' if t<34.36 else 'bag'}
 if t>=35.3:
  w=hallway(t,'bed')
  x,g,h=w['x'],w['g'],w['h'];phase=w['arm_phase'];p.feet=w['feet']
  for j,side in enumerate(['left','right']):
   u=e(t,35.3+.35*j+.028,35.3+.35*j+.322)
   v=p.feet[side];p.feet[side]=(v[0]+(1-u)*(-18.28 if not j else 16.78),v[1]+.02*(1-u))
  p.lean=w['lean'];p.squat=w['squat']+(.055 if t>=36.6 else .02);p.shift=w['shift']
  p.grips={'right':(x+h*.243,g-h*.31+phase*h*.017),'left':(x-h*.18,g-h*.345-phase*h*.06)};receipt['gait']=w
 if 24.58<=t<27.68:plan=fitting(t,p)
 r=composite_actor(im,'amin',x,g,h,p,False,dress_cinema)
 receipt['hat']='post_occluded' if t<=21.08 else 'post_revealing' if t<21.50 else 'post' if t<25.33 else 'held_or_worn'
 if 24.58<=t<27.68:hat_handoff(im,r,t,plan,receipt)
 L,R=r['grips']['left'],r['grips']['right'];N=r['neck']
 receipt.update(grips=r['grips'],neck=N,ankles=r['ankles'],target=p.grips)
 if t<20.29:
  tile=phone_art(False,round(-8-12*phone),.186,True)
  cy=L[1]-16+23*phone
  # Lower handset disappears behind the sewn left pocket at the body edge.
  rim=N[1]+51
  clip=round(min(tile.height,max(0,rim-cy+.5*tile.height))) if t>=20.04 else tile.height
  tile.paste((0,0,0,0),(0,clip,tile.width,tile.height))
  stamp(im,tile,(L[0],cy));restamp(im,r,'left')

 if 21.08<=t<21.57:
  # Right thumb takes the near corner off the chair, the far end swings clear
  # before his other hand catches it. Shoulder seam turns over as he opens it.
  u=e(t,21.08,21.55)
  if t<21.33:
   other=pair((1086,466),(R[0]+16,R[1]+26),e(t,21.08,21.33))
   curvecloth(im,R,other,58-28*u,fold=.65);bridge(im,r,'right',None)
  else:
   v=e(t,21.33,21.57)
   # Fold tucked into the near fist before the free edge spreads left.
   a=pair((R[0]-15,R[1]+25),L,v)
   curvecloth(im,a,R,38+20*v,fold=.8);bridge(im,r,'right',None)
 if 21.57<=t<22.28:
  curvecloth(im,L,R,58-15*e(t,21.89,22.28),fold=.69*(1-e(t,21.57,22.12)),neck=.55*e(t,21.98,22.28))
  for side in ['right','left']:restamp(im,r,side)
 if 22.28<=t<23.99:
  # Open elliptical neck, rolled stripes gathered against the chin. The
  # *same* registered torso gradually unrolls below this seam to the waist.
  v=e(t,22.28,22.51);through=e(t,22.49,22.9);down=e(t,22.52,24.06)
  mid=(L[0]+R[0])*.5;wide=(R[0]-L[0])*.5
  top=(L[1]+R[1])*.5
  hem=lp(top+40,N[1]+74*down+6,through)
  lip=lp(top,hem-10,through)
  dark='#06473e';green='#119683';cream='#f6e5c3'
  layer=Image.new('RGBA',(660,390));d=ImageDraw.Draw(layer);xx=mid-110;yy=lip-40
  def coords(pt):return tuple(round(3*v) for v in (pt[0]-xx,pt[1]-yy))
  def box(a,b,rx,ry):return (*coords((a-rx,b-ry)),*coords((a+rx,b+ry)))
  if through<.98:
   for g0 in (L,R):
    d.line([coords(g0),coords((g0[0],lip+2))],fill=dark,width=14)
    d.line([coords(g0),coords((g0[0],lip+2))],fill=green,width=8)
   rx=wide*(.54+.37*v)*(1-.65*through);ry=(10+8*v)*(1-through)
   d.ellipse(box(mid,top+5,rx,ry),fill='#173a34',outline=green,width=8)
  def band(u,f):
   z=2*u-1
   return coords((mid+wide*z*(1-.10*f*(1-through)),lp(lip+(1-z*z)*(15-13*through),hem+4*(1-z*z),f)+(R[1]-L[1])*.5*z*(1-through)+2*math.sin(u*8+f)))
  for a,b,col in [(0,1,dark),(.07,.9,green),(.26,.47,cream),(.66,.81,cream)]:
   d.polygon([band(i/40,a) for i in range(41)]+[band(i/40,b) for i in range(40,-1,-1)],fill=col)
  if t>23.73:layer.putalpha(layer.getchannel('A').point(lambda a:round(a*(1-e(t,23.73,23.99)))))
  im.alpha_composite(layer.resize((220,130),Image.Resampling.LANCZOS),(round(xx),round(yy)))
  if 22.49<=t<22.91:
   # The nape passes behind the rear collar. Re-expose the emerging face in
   # front of the back seam, with the near rim still overlapping the chin.
   emerged=Image.new('RGBA',(W,H))
   P._place(emerged,P._xhead('amin',ex,round(p.gaze[0]*12),round(p.gaze[1]*9),round(p.blink*8),round(p.mouth*8),round(h/1030,4),round(p.lean+p.head,1),False),N)
   cut=round(lip+12-11*through)
   emerged.paste((0,0,0,0),(0,cut,W,H));im.alpha_composite(emerged)
  for side in ['right','left']:restamp(im,r,side)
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
 if t>=35.3:
  if t>36.74:
   im.alpha_composite(bed_dressed.crop((1194,0,1280,540)),(1194,0))
  im.alpha_composite(CHAIR)
 if t<24.72:return cam(im,908,432,1.78),receipt

 if t<30.65:return cam(im,937,415,1.89),receipt
 if t<32.67:return cam(im,941,534,3.47),receipt
 if t<35.33:return cam(im,955,432,1.74),receipt
 return cam(im,957,366,1.32),receipt


# Original empty table foreground plate. Preserve table and chair structure
# over lower actor bodies, then stamp registered props and hand occlusion.
tablemask=Image.new('L',(W,H));td=ImageDraw.Draw(tablemask)
td.polygon([(466,526),(468,508),(518,492),(620,490),(718,492),(799,503),(814,524),(813,549),(789,568),(486,568),(464,548)],fill=255)
td.polygon([(491,556),(510,556),(505,687),(489,687)],fill=255);td.polygon([(770,552),(786,552),(789,687),(771,687)],fill=255)
TABLE=kitchen.convert('RGBA');TABLE.putalpha(tablemask.filter(ImageFilter.GaussianBlur(.5)))
dm=Image.new('L',(W,H));ImageDraw.Draw(dm).polygon([(1201,0),(1280,0),(1280,720),(1234,570),(1208,540)],fill=255);DOOR=kitchen.convert('RGBA');DOOR.putalpha(dm.filter(ImageFilter.GaussianBlur(.6)))
# Both doors are open. Approach the sill before turning behind the return wall.
def hallway(t,room):
 rows=([(35.3,908,605,344),(36.74,1104,526,281),(37.62,1120,425,190),(38.11,1192,403,158)] if room=='bed' else
       [(91.36,1094,631,336),(92.78,1117,511,281),(94.14,1113,414,194),(95.02,1247,402,165)])
 for a,b in zip(rows,rows[1:]):
  if t<=b[0]:break
 w=walking(t,a[0],b[0],(a[1:],b[1:]))
 w['sill']=rows[1][0];w['q']=e(t,rows[0][0],rows[-1][0])
 return w
@lru_cache(maxsize=8)
def turn_art(rear,key='head-side'):
 im=P.R.part_img('amin',key).convert('RGBA').copy()
 # Keep original head silhouette, hat and the original skin and contour paint.
 # The actor turns away as he enters. Hide his features on the far hemisphere.
 a=np.asarray(im).copy();h,w=a.shape[:2]
 if rear:
  for y in range(round(h*.23),round(h*.9)):
   row=a[y];inds=np.flatnonzero(row[:,3]>200)
   if len(inds)<50:continue
   end=inds[-1]-10
   start=int(w*.51)
   if end>start and y>h*.29:
    for x in range(start,end):
     if 90<y<182 and row[x,1]<100 and x<w*.7:continue
     row[x,:3]=row[int(w*.48),:3]
 # Omit detached collar on source profile.
 a[round(h*.95):,:,3]=0
 tile=Image.fromarray(a)
 return CL._apply(tile,CL._field(tile,'amin',key,False,'terrace'))
def turned(n,e,gx,gy,b,m,sc,ang,flip):
 t=DRAW_T
 rear=(36.6<=t<37.68 or 91.9<t<94.09)
 key='head-three-quarter' if (35.61<t<36.05 or 91.65<t<92.05) else 'head-side'
 tile=turn_art(rear,key)
 return P._warp(tile,P.R.PARTS[n,key]['pivot_px'],sc,ang,False)
def put_on_table(im,kind,x,y,w,depth=5):
 drop(im,(x,y),round(w*.45),depth,117)
 if kind=='tea':offset=round(w*.67)
 else:offset=round(prop(kind).height/prop(kind).width*w*.5*(.62 if kind=='bread' else 1))
 item(im,kind,(x,y-offset),w)
def place_setting(im,t,ar,sr):
 # One position per prop and one layer per owner. No second prop at rest
 # while a hand carries it. Food for work is already packed beside the tray.
 put_on_table(im,'bread',555,521,76)
 put_on_table(im,'oil',620,548,58)
 put_on_table(im,'teapot',696,519,82,7)
 k=ar['grips']['right']
 if t<61.04:item(im,'bread',(523,516),18)
 elif t<61.95:item(im,'bread',(k[0]+2,k[1]-6),18)
 held=62.75<=t<65.25
 cx,cy=k if held else (492,511)
 cx+=3;cy-=3
 tilt=19*e(t,63.35,63.84)*(1-e(t,64.55,64.97))
 if not held:drop(im,(cx,cy+22),16,4,143)
 glass=prop('tea').resize((30,43),Image.Resampling.LANCZOS)
 # Lower tea level after the sip, keeping the very same glass.
 level=e(t,63.78,64.72)
 if level:
  water=glass.crop((0,11,30,41)).resize((30,30-round(13*level)),Image.Resampling.LANCZOS)
  glass.paste(glass.crop((0,8,30,10)).resize((30,30)),(0,11))
  glass.paste(water,(0,41-water.height))
 stamp(im,glass.rotate(tilt,resample=Image.Resampling.BICUBIC,expand=True),(cx,cy))
 steam(im,cx,cy-16,t,.45-.19*level)
 if 60.61<=t<65.86:bridge(im,ar,'right',None,s=348/1030)
 def packet(x,y):
  if t>=80.38:
   pane=Image.new('RGBA',(W,H));item(pane,'foodbag',(x,y),46)
   pane.paste((0,0,0,0),(0,584,W,H));im.alpha_composite(pane)
  else:item(im,'foodbag',(x,y),46)
 if t<75.79:drop(im,(769,508),20,5,114);packet(769,482)
 elif t<79.08:
  a=sr['grips']['right'];u=e(t,78.82,79.08)
  pos=pair((a[0]-18,a[1]+9),(k[0]+18,k[1]+9),u);packet(*pos)
 elif t<79.84:packet(k[0]+18,k[1]+9)
 elif t<81.19:
  j=ar['grips']['left'];packet(j[0]-18,j[1]+9)
 if 75.52<t<79.24:restamp(im,sr,'right')
 if 78.56<t<80.15:bridge(im,ar,'right',None)
 if 79.45<t<81.26:bridge(im,ar,'left',None)


def kitchen_scene(t):
 im=cinema.start()
 cue=active(t);sp=None if cue is None else cue['speaker'];mi=energy(t)
 ag=649;sg=646;ah=348;sh=360
 # Amin enters from hallway, settles beside chair and table. Opposite characters
 # shift attention independently; no periodic gesture is used.
 walkinfo=None
 if t<39.8:
  walkinfo=walking(t,38.1,39.8,((485,649,348),(375,649,348)),False)
 # Rise, turn and make actual visible steps from chair toward doorway. A
 # moving close insert of carried bag/feet motivates a short travel ellipsis,
 # rather than a same-composition jump from left to right.
 elif 81.66<=t<83.35:
  walkinfo=walking(t,81.66,83.35,((375,649,348),(580,688,365)))
 elif 83.35<=t<84.3:
  # Match same rightward action, near doorway after the motivated cut.
  walkinfo=walking(t,83.35,84.3,((1018,631,336),(1094,631,336)))
 elif 91.36<=t:
  walkinfo=hallway(t,'kitchen')
 if walkinfo:ax,ag,ah,af=walkinfo['x'],walkinfo['g'],walkinfo['h'],walkinfo['feet']
 elif t>=84.3:ax,ag,ah,af=1094,631,336,{}
 else:ax,af=375,{}
 sx=888;sf={};su=0
 if 75.95<t<82.37:
  home=t>=79.35
  step=walking(t,79.35 if home else 75.95,82.37 if home else 78.63,((619,606,340),(888,646,360)) if home else ((888,646,360),(619,606,340)),True)
  sx,sg,sh,sf=step['x'],step['g'],step['h'],step['feet'];su=step['squat']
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
 seated=.135*e(t,39.62,40.22)*(1-e(t,81.18,81.66))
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
  rh=hold(t,[(60.5,*rest),(60.99,521,522),(61.10,521,522),(61.55,400,492),(61.97,399,492),(62.33,448,498),(62.66,492,511),(62.78,492,511),(63.49,397,496),(64.7,397,496),(65.25,492,511),(65.42,492,511),(66.1,*rest)])
  agp['right']=rh;ak['right']='grip';sw['right']=130*max(bite_u,tea_u)-74*window(60.5,60.99,61.15,61.48)
 bp=(sx-67-23*talk_s,sg-113-47*talk_s)
 sgp={};carry=window(75.26,75.78,79.2,79.62)
 if 75.26<=t<79.62:
  u=e(t,75.94,76.29)*(1-e(t,78.17,78.61))
  target=pair((787,473),(526,478),e(t,75.95,78.63))
  # Supplied grip follows the moving shoulder on the carrying steps.
  target=pair(target,(sx-99,sg-181),u)
  sgp['right']=pair(bp,target,carry)
 handover=window(78.12,78.77,79.32,79.75)
 if 78.18<=t<80.77:
  agp['right']=hold(t,[(78.18,440,566),(78.91,490,478),(79.22,490,478),(79.81,363,510),(79.96,363,510),(80.42,446,547),(80.77,430,566)])
  ak['right']='grip';sw['right']=90*window(79.1,79.7,79.93,80.4)
 if t<39.8:
  agp['left']=pair((ax-76,ag-107),(305,567),e(t,39.22,39.78));ak['left']='grip'
 if 79.34<=t<81.66:
  agp['left']=hold(t,[(79.34,322,565),(79.81,399,510),(79.96,399,510),(80.42,323,542),(81.1,323,603),(81.41,321,553),(81.61,305,567),(82.07,305,567),(82.53,301,541),(83.17,288,526),(83.69,296,538)])
  ak['left']='grip';sw['left']=-77*window(79.34,79.75,80.02,80.5)
 if t>=81.66:
  agp['left']=(ax-ah*.209,ag-ah*.303);ak['left']='grip'
 bow=0
 if 80.17<t<83.48:ae='tracking'
 if t>=83.35 and sp!='amin':ae='tracking'
 if t>=84.0:se='tracking' if t<87.5 else 'happy'
 if t>=83.35:aa=(ax+55,ag-110-34*window(84.32,84.91,86.35,87))

 # Place mother nearer to real tabletop using anchored hand.
 sr=composite_actor(im,'souad',sx,sg,sh,P.Pose(expr=se,gaze=((.78 if t>=83.35 else -.95),.18 if 75<t<80 else -.05),head=-4-5*talk_s,lean=-4*talk_s,shift=-.008*talk_s,blink=blink(t,[38.7,42.2,49.6,54.9,61.2,65.8,70.5,74.6,81.3,87.6,91.6]),mouth=mi if sp=='souad' else 0,hands={'right':bp},grips=sgp,feet=sf,squat=su,wrist={'right':68*carry},kinds={'right':'grip' if 75.5<t<79.33 else 'open'},elbows={'right':(-.8,.65)}),True)
 apose=P.Pose(expr=ae,gaze=((-1 if t>=83.35 or 79.7<t<81.66 else .65),.65 if tea_u or 78.65<t<82.33 else -.88 if 82.4<t<83.35 else -.06),head=5*tea_u-4*talk_a-10*bow,lean=walkinfo['lean'] if walkinfo else 4*talk_a-3*tea_u+9*handover-4*bow+13*window(60.5,60.99,61.14,61.65),shift=walkinfo['shift'] if walkinfo else .012*talk_a+.024*handover+.036*window(60.5,60.99,61.14,61.65),squat=(walkinfo['squat']+(.035 if t>=81.66 else 0)) if walkinfo else seated,blink=blink(t,[39.3,41.5,45.7,48.3,53.5,56.8,60.8,63.9,67.1,72.3,77.0,80.1,86.9,90.5]),mouth=mi if sp=='amin' else 0,hands={'right':aa,'left':ap},grips=agp,kinds=ak,wrist=sw,feet=af,elbows={'right':(.75,.7),'left':(-.8,.6)})
 ar=composite_actor(im,'amin',ax,ag,ah,apose,False)
 # Table artwork in front of resting bodies, while visible hands come forward.
 im.alpha_composite(TABLE)
 if t<39.8 or t>=81.66:handle=ar['grips']['left']
 else:handle=(305,567)
 if not (81.66<=t<83.35):bag(im,handle,65*ah/348)
 place_setting(im,t,ar,sr)
 if 81.66<=t<83.35:
  # He walks along the near edge of the table, so the table is behind him.
  ar=composite_actor(im,'amin',ax,ag,ah,apose,False)
  handle=ar['grips']['left'];bag(im,handle,65*ah/348)
 if t<39.8 or t>=81.33:restamp(im,ar,'left')
 if t>92.78:im.alpha_composite(DOOR)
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
 elif t<80.5:box=(203,174,1027,637.5);shot='pack breakfast'
 elif t<82.40:box=(62,165,973,677.44);shot='rise and first departure steps'
 elif t<83.35:
  # Low medium tracking insert: actor carries the real bag while walking.
  # A foreground chair/table mask is already in the composite.
  z=2.65;half=W/(2*z);cx=max(half,min(W-half,ax+20));cy=H-H/(2*z)
  box=(cx-half,cy-H/(2*z),cx+half,cy+H/(2*z));shot='walk with bag, match-action insert'
 elif t<92:box=(508,208,1280,642.25);shot='farewell at door'
 else:box=(484,192,1280,639.75);shot='exit toward stairs'
 return crop(im,box),{'shot':shot,'speaker':sp,'amin_hand':ar['grips']['right'],'souad_hand':sr['grips']['right'],'tea_u':tea_u,'amin_left':ar['grips']['left'],'handle':handle,'packet_owner':'table' if t<75.79 else 'Souad' if t<79.08 else 'Amin R' if t<79.84 else 'Amin L' if t<81.19 else 'packed','tea_owner':'Amin' if 62.75<=t<65.25 else 'table','cap_on':CAP_ON,'gait':walkinfo,'actual_ankles':ar['ankles']}
def render(f):
 t=f/FPS;state(t)
 if t<19.75:r=bedroom(t)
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
