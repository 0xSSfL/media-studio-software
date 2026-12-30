from pathlib import Path
import os,sys,multiprocessing as mp,json,time,importlib,functools,math
from direction import *
from PIL import Image, ImageDraw,ImageFilter,ImageEnhance
import numpy as np
N=int(sys.argv[1])
ROOT=Path.cwd()
BASE=(next(Path("src/3").glob("s03-bus*/*Editable")) if N==3 else Path("src")/str(N)).resolve()
DEST=ROOT/'qa'/str(N);DEST.mkdir(exist_ok=True)
sys.path.insert(0,str(BASE/'source'))
os.chdir(BASE)
if N==2 and (BASE/'new-dry.wav').exists():os.environ['HOUMA_D031_DRY']=str(BASE/'new-dry.wav')
M=importlib.import_module('s0'+str(N))
P=M.P
import details
details.apply(M,N)
orig=M.actor
def actor(frame,cin,n,x,g,h,p,*args,**kwargs):
 f=F
 if N==4 and n=="amin" and 1380<=f<1383:
  p.grips["left"]=[(980,338),(1000,308),(1020,280)][f-1380];p.wrist["left"]=0;p.kinds["left"]="grip"
 if N==3 and n=='hassan':
  # retain full eye and jaw contour in 3/4, with a small passing glance
  M.PV.TURN*=.42-.18*hold(f,358,385,414,446)
  M.PV.LOOK*=1-.85*hold(f,350,367,408,437)
  p.lean-=2.7*M.PV.TURN;p.head+=2.4*hold(f,255,291,322,353)
 if N==3 and n=='amin':
  p.squat+=.023*hold(f,101,106,107,116);p.head-=3*hold(f,102,109,110,119)
 from acting import perform
 perform(N,M,F,n,x,g,h,p)
 if N==5 and n=="hamza":details.take(p,f)
 r=orig(frame,cin,n,x,g,h,p,*args,**kwargs)
 if N==4 and n=="amin" and (875<=f<900 or 1362<=f<1420):
  import pickup
  pickup.foreground(r,p,f,M)
  if 1380<=f<1383:
   global bridge
   bridge=r["restamp"]
 return r
M.actor=actor
if N==4:
 prior=M.tape
 def tape_with_release(im,*a,**kw):
  prior(im,*a,**kw)
  if 1380<=F<1383:bridge(im,"left")
 M.tape=tape_with_release
from acting import frame as reframe
cam=M.camera
M.camera=lambda im,x,y,z:cam(im,*reframe(M,N,F,x,y,z))
if N==6:M.lunch.actor=actor
@functools.lru_cache(1)
def steps():
 # painted tread detail in the palette of the existing route 18 coach
 base=Image.open(M.ART/'bus-src-000.png').convert('RGB').resize((1280,720))
 im=base.crop((865,547,1280,717)).resize((1280,720),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(2))
 d=ImageDraw.Draw(im)
 d.rectangle((0,0,1280,325),'#283837')
 d.rectangle((0,0,230,640),'#31695f')
 for x,c,w in [(18,'#83a28f',4),(210,'#112b2c',18),(195,'#599284',4),(231,'#c7a15f',15),(241,'#74532c',4),(255,'#172023',9)]:
  d.line((x,0,x,630),c,w)
 for y in (85,520):
  for x in (29,172):
   d.ellipse((x-6,y-6,x+6,y+6),'#143435');d.ellipse((x-5,y-6,x+3,y+2),'#94aca2')
 d.rectangle((242,310,900,635),'#263334')
 for x,y in [(900,449),(708,306),(510,163)]:
  d.rectangle((242,y,x,y+151),'#243131')
  for j in range(7):d.line((248,y+48+j*14,x-5,y+48+j*14),'#3d4946',4)
  d.polygon([(242,y),(x,y),(x-68,y-56),(242,y-56)],'#4c5551')
  for j in range(9):d.line((244,y-j*6,x-j*7,y-j*6),'#303938',3)
  d.rectangle((242,y,x,y+24),'#c48c33');d.line((244,y,x-3,y),'#fbd57a',5)
  d.line((249,y+26,x,y+26),'#141f1d',5)
  for k in range(267,x-10,110):d.ellipse((k,y+9,k+6,y+15),'#765326')
 for x,w,c in [(353,36,'#2d2119'),(353,29,'#c28530'),(347,9,'#ffdf86')]:d.line((x,0,x,121),c,w)
 d.ellipse((319,111,387,130),'#151e1c')
 d.polygon([(0,633),(901,600),(1050,679),(0,719)],fill='#493d35')
 d.line((0,634,900,601),'#c5ac83',6)
 d.polygon([(910,0),(1280,0),(1280,582),(909,597)],'#377067')
 for y,c in [(85,'#e4d4ad'),(117,'#223d3f'),(274,'#5a8d79')]:d.rectangle((910,y,1280,y+8),c)
 for x,w,c in [(909,35,'#152626'),(933,9,'#8eac94'),(958,9,'#1d4341')]:d.line((x,0,x,592),c,w)
 a=np.array(im).astype(float);yy,xx=np.indices(a.shape[:2])
 a*=np.clip(.77+.23*xx/1280+.16*yy/720,.69,1.18)[:,:,None]
 a+=np.random.default_rng(19).normal(0,3,(*a.shape[:2],1))
 return Image.fromarray(np.clip(a,0,255).astype('uint8')).convert('RGBA')
def board(f):
 t=f-49;im=steps().copy()
 # Side-on match to the shoe insert in S01. Both trailing shoes clear each nosing.
 for k,(a,b,c,d),start in [(0,((1010,634),(819,446),(454,160),(231,-97)),1),(1,((1170,666),(644,303),(287,3),(45,-198)),14)]:
  x,y=a;ang=0
  for j,(q,r) in enumerate(zip((a,b,c),(b,c,d))):
   l=start+24*j
   if t>=l:x,y=step(t,l,l+16,q,r,71);ang=12*sin(pi*ease(t,l,l+16))
  if y<-30:continue
  shadow=Image.new('RGBA',im.size);sd=ImageDraw.Draw(shadow)
  for u,v in (a,b,c):
   power=max(0,1-abs(y-v)/72)*max(0,1-abs(u-x)/135)
   if power:sd.ellipse((x-131,v-14,x+68,v+10),fill=(22,15,11,round(172*power)))
  im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)))
  ankle=(x,y-18);knee=(x-80-105*sin(pi*ease(t,start,start+16)),y-369)
  d=ImageDraw.Draw(im)
  for col,width in [('#291910',30),('#502e1b' if k==0 else '#6a3f24',21),('#8f5933',5)]:
   d.line([(knee[0]+38,-100),knee,ankle],col,width,joint='curve')
  shoe=M.day_shoe('left').resize((188,99),Image.Resampling.LANCZOS)
  if not k:shoe=ImageEnhance.Brightness(shoe).enhance(.78)
  shoe=shoe.rotate(-ang,Image.Resampling.BICUBIC,center=(131,45))
  im.alpha_composite(shoe,(round(x-131),round(y-50)))
 return im.convert('RGB'),{'shot':'step aboard'}
def draw(f):
 global F
 F=f
 if N==3 and 49<=f<102:return board(f)
 im,r=M.render(f)
 return im,r
def job(f):
 im,r=draw(f)
 im.save(DEST/('%04d.png'%f),compress_level=1)
 return f,r
frames=[f for s in sys.argv[2:] for f in (range(*map(int,s.split(':'))) if ':' in s else [int(s)])]
t=time.time()
with mp.get_context('fork').Pool(min(len(frames),int(os.getenv('WORKERS','6')))) as pool,open(DEST/('take-%d-%d.jsonl'%(frames[0],frames[-1])),'w') as log:
 for i,(f,r) in enumerate(pool.imap_unordered(job,frames)):
  print(json.dumps((f,r),default=float),file=log,flush=True)
  if i%100==0:print(i,f,round(time.time()-t,2),flush=True)
