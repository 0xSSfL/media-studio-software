"""Isolated S06 V4 blocking study. Run beside s06-finish-v4; production files read only."""
from pathlib import Path
import sys,math,json,copy,functools
from PIL import Image,ImageDraw,ImageOps,ImageFilter
import numpy as np
BASE=Path(__file__).resolve().parent.parent/'s06-finish-v4'
sys.path.insert(0,str(BASE/'source'))

import s06 as S,day_common as D,character_look as C
P=S.P
# All waypoints and masks in unzoomed 1280x720 stage pixels. Column 0 = native frame.
# V4 open paving. Keep departure to the right and retain four Foley contacts.
outside=[(1324,522,579,390),(1336,522,579,390),(1355,543,596,398),(1369,575,620,407),(1384,606,640,414),(1402,639,654,419),(1410,644,655,419)]
def route(keys,f):
 for a,b in zip(keys,keys[1:]):
  if f<=b[0]:break
 u=max(0,min(1,(f-a[0])/(b[0]-a[0])))
 # Hermite tangent shared between neighboring spans, no stops at the keys
 i=keys.index(a);prev=keys[max(0,i-1)];nxt=keys[min(i+2,len(keys)-1)]
 def at(j):
  m=(b[j]-prev[j])/(b[0]-prev[0]);n=(nxt[j]-a[j])/(nxt[0]-a[0])
  if a[j]==b[j]:return a[j]
  return a[j]+(b[j]-a[j])*u*u*(3-2*u)+(b[0]-a[0])*u*(1-u)*((1-u)*m-u*n)
 return tuple(at(j) for j in (1,2,3))
def walk(f):
 keys=outside
 x,g,h=route(keys,f)
 stops=[1336,1355,1369,1384,1402,1418]
 # True passing step. Each foot remains still through its partner's swing.
 def land(i,k):
  a,b,c=route(keys,(stops[i]+stops[min(i+1,len(stops)-1)])*.5 if i>0 else keys[0][0])
  width=.074 if not i else .012
  return (a+k*c*width+(12 if i==4 else 0),b-c*.023+(0 if not i else k*3))
 feet={};swing=0
 for k,side in [(-1,'left'),(1,'right')]:
  pt=land(0,k)
  for i in range(1 if k==1 else 2,len(stops)-1,2):
   q=S.e(f,stops[i-1],stops[i]);v=land(i,k)
   if q<=0:break
   lift=math.sin(q*math.pi)
   if lift>.0001:swing=lift*k
   pt=(S.mix(pt[0],v[0],q),S.mix(pt[1],v[1],q)-h*.029*lift)
  feet[side]=pt
 return x,g,h,feet,swing
@functools.lru_cache(64)
def head(turn,rear,left):
 # Draw one face over the original graded clean head, turning on the native pivot.
 src=P.R.part_img('amin','head-base').convert('RGBA')
 blank=C._apply(src,C._field(src,'amin','head-base',left,'amber'))
 im=P._phase2_get_material('amin','head-neutral',left).copy()
 mask=Image.new('L',im.size);d=ImageDraw.Draw(mask)
 d.polygon([(128,186),(352,128),(411,157),(451,204),(453,320),(380,427),(168,429),(132,296)],fill=255)
 for x0,y0 in [(226,205),(380,179)]:
  blank.paste(blank.crop((x0-43,y0+21,x0+43,y0+64)).resize((86,32)),(x0-43,y0-16))
 im.paste(blank,(0,0),mask.filter(ImageFilter.GaussianBlur(6)))
 if left:im=ImageOps.mirror(im)
 ink='#412315';d=ImageDraw.Draw(im)
 u=turn/10;r=rear/10;sg=-1 if left else 1
 cx=230 if left else 278
 def x(dx):return round(cx+sg*dx)
 def box(a,b,c,e):return (min(x(a),x(c)),b,max(x(a),x(c)),e)
 if r<.55:
  for j in [-1,1]:
   xx=147*u+j*56*(1-.51*u)+r*60
   ww=round((42-5*u)*(1-.9*r)*(1 if j<0 else max(0,1-1.2*u)))
   if ww<5 or xx+ww>207:continue
   yy=314+5*u
   d.arc(box(xx-ww-5,yy-64,xx+ww,yy-17),194,343,fill=ink,width=8)
   d.ellipse(box(xx-ww,yy-17,xx+ww,yy+17),fill='#fff4db',outline=ink,width=2)
   d.ellipse(box(xx+ww*.4-8,yy-9,xx+ww*.4+8,yy+10),fill=ink)
   d.ellipse(box(xx+ww*.4-4,yy-6,xx+ww*.4,yy-2),fill='white')
  xx=149*u+22*r
  d.arc(box(xx-20,350,xx+17,370),16,162,fill=ink,width=5)
 return im
def moving_actor(frame,cin,n,x,g,h,p,*args,**kw):
 if n=='hamza' and F>=1325:
  p.gaze=(-.8+.39*S.e(F,1352,1409),.02+.58*S.e(F,1332,1403));p.head=2.8*S.e(F,1330,1398)
 if n!='amin' or F<1325:return original(frame,cin,n,x,g,h,p,*args,**kw)
 sg=1
 x,g,h,feet,swing=walk(F)
 t=S.e(F,1329,1346)
 r=0
 side=t
 p.feet=feet;p.lean=sg*(3*t-2*r);p.head=-sg*t;p.turn=sg*side;p.shift=0.
 p.hands={};p.grips={};p.kinds={};p.knees={};p.squat=0
 oldatt=P.R.attach;oldhead=P._xhead;oldpart=P._xpart;att=copy.deepcopy(oldatt('amin'))
 # Project hip and shoulder separation. Match the reach guard to the existing 2-bone chain.
 for k,part in [(-1,'left'),(1,'right')]:
  for group,mul in ((['hip','knee','ankle'],.81),(['shoulder','elbow','wrist'],.58)):
   diff=(246-att[group[0]+'_'+part][0])*mul*side
   for j in group:att[j+'_'+part][0]+=diff
  hp=att['hip_'+part];tx,ty=feet[part]
  dx=tx-x-(hp[0]-246)*h/1030
  p.squat=max(p.squat,(ty-g+(1030-hp[1])*h/1030-math.sqrt(max(0,(.245*h)**2-dx*dx))+.3)/h)
  p.knees[part]=(sg if side>.58 else k,.09)
  ax=x+k*(.152-.073*side)*h
  p.hands[part]=(ax-.96*(feet[part][0]-x-k*.012*h)*t,g-h*(.29+.012*abs(swing))+h*p.squat)
  p.kinds[part]='fist' if k<0 else 'open'
  if k<0:
   p.grips[part]=(x-h*(.125-.067*t),g-h*(.409-.01*t));p.kinds[part]='grip';p.wrist[part]=0
  p.elbows[part]=(-.68,.7)
 p.squat=max(p.squat,.002+.002*(1-abs(swing)))
 def drawhead(n,e,gx,gy,b,m,scale,ang,flip):
  if t<.27:return oldhead(n,e,gx,gy,b,m,scale,ang,flip)
  return P._warp(head(round(t*10),round(r*10),False),[254,521],scale,ang,False)
 def part(n,key,scale,ang,flip):
  if key.startswith('foot-') and t>.4:
   return oldpart(n,'foot-right',scale,ang,False)
  if key=='torso':
   a=P._phase2_get_material(n,key);b=P.R.PARTS[n,key]['pivot_px'];u=1-.185*side
   return P._warp(a.resize((round(a.width*u),a.height),Image.Resampling.LANCZOS),(b[0]*u,b[1]),scale,ang,False)
  return oldpart(n,key,scale,ang,flip)
 P._xhead=drawhead;P.R.attach=lambda name:att if name=='amin' else oldatt(name);P._xpart=part
 sc=S.factor(frame);stage=Image.new('RGBA',frame.size)
 try:receipt=S.logical_receipt(P.draw_actor(stage,n,x*sc,g*sc,h*sc,S.scaled_pose(p,sc)),sc)
 finally:P._xhead=oldhead;P.R.attach=oldatt;P._xpart=oldpart
 # Shoulder bag stays on its proper side and swings toward back with torso.
 sx,sy=receipt['shoulders']['left'];bag=D.pack_tile(round(h*sc))
 bx=sx+h*(-.037-.070*side);by=sy-.035*h+abs(swing)*h*.009
 pack=Image.new('RGBA',frame.size);pack.alpha_composite(bag,(round(bx*sc-bag.width*.5),round(by*sc)))
 grip=receipt['grips']['left']
 strap=[(bx,by+.048*h),(sx,sy-.009*h),grip,(bx,by+.16*h)]
 pack.alpha_composite(stage);stage=pack
 D.line(ImageDraw.Draw(stage),strap,sc,fill='#213930',width=max(2,round(.014*h)),joint='curve')
 receipt['restamp'](stage,'left')
 bb=stage.getbbox();cin.actor(frame,stage.crop(bb),bb[:2],feet=[S.xy((v[0],v[1]+h*.014),sc) for v in receipt['ankles'].values()],shadow=.85,wrap=.31)
 rows.append(dict(f=F,strap_error=math.dist(grip,p.grips['left']),root=[x,g,h],feet=feet,ankles=receipt['ankles'],turn=t,rear=r,err=max(math.dist(feet[k],v) for k,v in receipt['ankles'].items())))
 return receipt
original=S.actor;rows=[]
def render(f):
 global F
 F=f;S.actor=moving_actor
 try:return S.render(f)[0]
 finally:S.actor=original
if __name__=='__main__':
 fs=list(map(int,sys.argv[1:]))
 for f in fs:render(f).save(f'{f}.jpg',quality=93)
 print(len(rows),max([a['err'] for a in rows]+[0]))
 Path('sample-'+str(fs[0])+'.json').write_text(json.dumps(rows))
