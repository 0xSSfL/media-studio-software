"""Warehouse Monday: greeting, genuine label mix-up, sleeve correction, two-person lift D045–D063."""
from work_common import *
from action_library import finite_depth_walk,ownership
from workshop_seat import draw_chair,seated_pose,HX,HG,HH
import courier_variant as Courier
Courier.install(P)
T=Timeline(4);set_light(P,'cafe');SIDI='سيدي مومن';HAY='الحي المحمدي'
# Same bag art/size as approved S03 final. Hand handle ownership is explicit.
@functools.lru_cache(maxsize=8)
def bag_tile(sc):return photo(ROOT/'carry.png').resize((round(.186*320*sc),round(.24*320*sc)),Image.Resampling.LANCZOS)
def low_walk(n,x0,x1,g,h,t,a,b,flip=False,cycle=.95):
 x,ft=walk(n,x0,x1,g,h,t,a,b,flip,cycle)
 if ft.active:
  for k,v in list(ft.items()):
   base=anchor(n,x,g,h,k,flip)[1];ft[k]=(v[0],base+(v[1]-base)*.52)
 return x,ft
def bag_at(frame,x,y):
 sc=factor(frame);p=bag_tile(sc);frame.alpha_composite(p,(round(x*sc-p.width/2),round(y*sc)))
def courier_actor(frame,x,g,h,p,flip=False,turn=0.,look=0.):
 Courier.TURN=turn;Courier.LOOK=look;Courier.ACTIVE=True
 try:return actor(frame,work,'hassan',x,g,h,p,flip)
 finally:Courier.ACTIVE=False
def render(f):
 t=f/24;q=T.preceding(f);id=q['id'];sp=SP.get(q['speaker']);act=T.action(f);aid=act['action'] if act else ''
 frame=stage(work)
 # No repetitive miniature extra crossing the workshop. One courier only,
 # motivated by the spoken delivery cue, stays on the actual doorway path.
 # One entrance only. S03 has already brought Amin into the warehouse
 # and established seated Hamza. Start with the exact matched stage.
 if f<228:
  draw_chair(frame)
  stand=e(t,107/24,148/24)
  if f<148:
   hp=seated_pose(pose,T,f,stand)
   hp.expr='sheepish' if 86<=f<107 else 'tracking'
   hr=actor(frame,work,'hamza',HX,HG,HH,hp)
  else:
   hx,hg,hh,hf=finite_depth_walk(anchor,'hamza',(HX,HG,HH),(658,505,345),t,148/24,194/24,False,1.05)
   hp=pose(T,'hamza',f,'tracking' if f<190 else 'sheepish',gaze=(.68,.03),head=2,feet=hf)
   hr=actor(frame,work,'hamza',hx,hg,hh,hp)
  # Greeting begins from exact S03 final stance; Hamza looks toward Amin.
  # Amin steps left only after Hamza rises, takes his bag handle, then
  # puts it on the now empty chair. No second entrance or disappearance.
  ax,af=low_walk('amin',588,502,552,320,t,183/24,208/24,False,.9)
  expr='happy' if f<12 else 'sheepish' if f<80 else 'tracking'
  ap=pose(T,'amin',f,expr,gaze=(-.62,.03 if f<178 else .38),head=2+2.8*T.q('D045',t),lean=0,feet=af)
  bag_on=f<201
  handle0=(ax-320*.147,552-320*.505);u=e(t,201/24,224/24)
  bx=mix(handle0[0],407,u);by=mix(handle0[1],403,u)
  if 196<=f<225:
   ap.grips['left']=(bx,by+5);ap.kinds['left']='grip';ap.wrist['left']=0
  ar=actor(frame,work,'amin',ax,552,320,ap,bag_on=bag_on)
  if not bag_on:
   bag_at(frame,bx,by)
   if f<225:ar['restamp'](frame,'left')
  return camera(frame,665,347,1.0),{'shot':'greeting, seated reply, purposeful bag placement','cue':id,'chair':'seated' if f<107 else 'rising' if f<148 else 'empty','backpack':'shoulder' if bag_on else 'hand' if f<225 else 'chair','amin_root':[ax,552,320]}
 # Motivated editorial shift while Hamza finishes response: parcel is
 # brought from storage. Amin has stowed his bag and takes his work place.
 draw_chair(frame);bag_at(frame,407,403)
 ax,ag,ah=948,491,425;hx,hg,hh=680,510,427;af={};hf={}
 # Box positions and label states are coherent through all shots.
 bx1,by1,bw1=829,323,143;bx2,by2,bw2=975,312,112
 # Two visible paper strips, one physical location per strip, all the time.
 bad=900<=f<1380;correct=f>=1420
 states={'SIDI':'table','HAY':'table'}
 if f>=860:states['HAY']='amin-left'
 if f>=875:states['SIDI']='amin-right'
 if f>=898:states['HAY']='box1'
 if f>=896:states['SIDI']='sleeve'
 if f>=1362:states['HAY']='amin-left'
 if f>=1380:states['HAY']='box2'
 if f>=1383:states['SIDI']='amin-left'
 if f>=1420:states['SIDI']='box1'
 aex='sheepish' if id in ('D047','D054','D055','D056','D057','D058','D063') else 'happy' if id in ('D045','D049','D055','D059') else 'tracking'
 he='sheepish' if id in ('D046','D048','D056') else 'deadpan' if id in ('D050','D054','D058','D060') else 'tracking'
 aq=T.q('D047',t)+T.q('D049',t)+T.q('D051',t)+T.q('D055',t)+T.q('D057',t)+T.q('D059',t)+T.q('D061',t)+T.q('D063',t)
 hq=T.q('D046',t)+T.q('D052',t)+T.q('D054',t)+T.q('D058',t)+T.q('D060',t)+T.q('D062',t)
 ap=pose(T,'amin',f,aex,gaze=(-.62,.4 if bad or id in ('D057','D058','D059') else .02),head=3*aq,lean=-2*aq,hands={'left':(ax-70-25*aq,ag-128-50*aq)},kinds={'left':'open'},feet=af)
 hp=pose(T,'hamza',f,he,gaze=(.64,.46 if id in ('D052','D054','D058','D060') else .03),head=-3*hq,lean=2*hq,hands={'right':(hx+65+39*hq,hg-137-54*hq)},kinds={'right':'open'},feet=hf)
 # First parcel placement during response finish; second clear of glass,
 # drawn left of the actual glass rim at x1084. Boxes reach counter while
 # actor hands remain coupled, with a full settle.
 if f<259:
  u=e(t,228/24,259/24);bx1,by1=mix(742,829,u),mix(343,323,u);hp.grips['right']=box_anchors(bx1,by1,bw1)['left'];hp.kinds['right']='grip';hp.wrist['right']=0
 if 228<=f<322:
  # Begin on shelf above and left of the glass; arc toward final parcel
  # position with enough elevation to clear rim. Settle after translation.
  down=e(t,260/24,281/24);u=e(t,281/24,321/24)
  bx2=mix(1100,975,u);by2=mix(246,305,down)+7*u
  if f>=260:ap.grips['right']=box_anchors(bx2,by2,bw2)['left'];ap.kinds['right']='grip';ap.wrist['right']=0
 applying=860<=f<900;peeling=1362<=f<1424
 reveal=id=='D058' or peeling
 if states['SIDI']=='sleeve' or reveal:
  raise_u=e(t,1294/24,1308/24)*(1-e(t,1362/24,1383/24))
  ap.hands['right']=(ax+117+7*raise_u,ag-225-24*raise_u);ap.kinds['right']='fist'
 h_label=(978,367);s_label=(907,367)
 def frontpos(x,y,w):
  return(x-4,y+parcel.height*w/parcel.width*.19)
 b1pos=frontpos(bx1,by1,bw1);b2pos=frontpos(bx2,by2,bw2)
 if states['HAY']=='amin-left':
  if f<900:lp=ownership(t,860/24,898/24,h_label,b1pos)[0]
  else:lp=ownership(t,1362/24,1380/24,b1pos,b2pos)[0]
  ap.grips['left']=lp;ap.kinds['left']='grip';ap.wrist['left']=0
 if states['SIDI']=='amin-right':
  rp=ownership(t,875/24,896/24,s_label,(ax+86,ag-221))[0];ap.grips['right']=rp;ap.kinds['right']='grip';ap.wrist['right']=0
 if states['SIDI']=='amin-left':
  lp=ownership(t,1383/24,1420/24,(ax+86,ag-229),b1pos)[0];ap.grips['left']=lp;ap.kinds['left']='grip';ap.wrist['left']=0
 # Two-person actual lift: palms at opposite box anchors; carry changes world
 # position and planted steps during exact action gap after spoken count.
 lifting=id in ('D060','D061','D062') or aid=='carry-box-out';carry=aid=='carry-box-out';handoff=None;liftactive=id=='D062' and t>T.b('D062')-1.4 or carry
 if lifting:
  cx=837;cy=313;cw=166
  if liftactive:lift=e(t,T.b('D062')-1.4,T.b('D062')+.1);cy-=30*lift
  if carry:
   a=act['start_f']/24;b=act['end_f']/24;u=e(t,a,b);cx=mix(837,740,u);cy=mix(283,348,u);cw=mix(166,126,u);ax,af=low_walk('amin',948,856,ag,ah,t,a,b,False,.84);hx,hf=low_walk('hamza',680,614,hg,hh,t,a,b,False,.85);ap.feet=af;hp.feet=hf
  ba=box_anchors(cx,cy,cw)
  if carry and t>=a+2.30:
   # Arrival at the doorway gives the waiting courier legitimate ownership.
   # She takes the same rigid box from both lower anchors before they release.
   hhandoff=e(t,a+2.30,a+2.85);handoff=hhandoff
  # Before correction he reaches tape, then both actual bottom edge contacts.
  agp=ba['top'] if id=='D060' and t<T.a('D060')+1.2 else ba['right'];hgp=ba['left'];ap.grips={'left':agp};ap.wrist={'left':0};ap.kinds={'left':'grip'};hp.grips={'right':hgp};hp.wrist={'right':0};hp.kinds={'right':'grip'}
 else:agp=hgp=None
 if 1758<=f<1852:
  # Doorway depth: enter across real courtyard opening, then wait. The
  # courier later approaches behind the counter and the table matte occludes
  # only its actual wood. No cloned Souad/mother or random repeated passer.
  xx,gg,ch,ff=finite_depth_walk(anchor,'hassan',(736,367,136),(758,492,330),t,1758/24,1852/24,False,1.0)
  cp=pose(T,'hassan',f,'tracking',gaze=(.18,.1),feet=ff,head=.5*math.sin(t*1.1))
  courier_actor(frame,xx,gg,ch,cp)
 if f>=1874:
  ax,af=low_walk('amin',856,948,ag,ah,t,1874/24,1940/24,False,.86)
  hx,hf=low_walk('hamza',614,680,hg,hh,t,1874/24,1940/24,False,.86)
  ap.feet=af;hp.feet=hf
  ap.hands={'left':(ax-65,ag-130)};hp.hands={'right':(hx+65,hg-135)}
 # Slide the already-labelled lighter second carton to accessible pickup
 # side only after returning. It stays physically on the tabletop, ready
 # for the courier's second collection; never silently vanishes.
 if f>=1942:
  u=e(t,1942/24,1990/24);bx2=mix(975,845,u);by2=mix(312,323,u)
  if f<1990:ap.grips['left']=box_anchors(bx2,by2,bw2)['left'];ap.kinds['left']='grip';ap.wrist['left']=0
 if handoff is not None:
  cp=pose(T,'hassan' ,f,'tracking',gaze=(.05,.52),grips={'left':ba['left'],'right':ba['right']},wrist={'left':0,'right':0},kinds={'left':'grip','right':'grip'})
  cour=courier_actor(frame,cx,ag+1,330,cp)
  if handoff>.82:
   ap.grips={};ap.hands={'left':(ax-66,ag-140)};hp.grips={};hp.hands={'right':(hx+65,hg-140)}
 if 1874<=f<1960:
  u=e(t,1874/24,1960/24);xx,gg,hh2,feet=finite_depth_walk(anchor,'hassan',(740,492,330),(810,326,95),t,1874/24,1960/24,False,.88)
  cy2=mix(348,290,u);cw2=mix(126,43,u);a2=box_anchors(xx,cy2,cw2);cp=pose(T,'hassan',f,'tracking',gaze=(.02,.25),feet=feet,grips={'left':a2['left'],'right':a2['right']},wrist={'left':0,'right':0},kinds={'left':'grip','right':'grip'})
  turn=e(t,1874/24,1892/24);look=e(t,1872/24,1880/24);rr=courier_actor(frame,xx,gg,hh2,cp,turn=turn,look=look);box(frame,xx,cy2,cw2,SIDI,True);rr['restamp'](frame,'left');rr['restamp'](frame,'right')
  if f>=1930:door_jamb(frame)
 hr=actor(frame,work,'hamza',hx,hg,hh,hp)
 ar=actor(frame,work,'amin',ax,ag,ah,ap,bag_on=False);tablemask(frame)
 # Every label is stamped exactly once at its current owner. No duplicate tabletop copy.
 done=t>=T.b('D062')+3.2
 if not done and not lifting:box(frame,bx1,by1,bw1,HAY if states['HAY']=='box1' else SIDI if states['SIDI']=='box1' else None,correct)
 box(frame,bx2,by2,bw2,HAY if states['HAY']=='box2' else None,correct)
 tape(frame,1052,357)
 if 228<=f<259:hr['restamp'](frame,'right')
 if 260<=f<322:
  ar['restamp'](frame,'right');glass_front(frame)
 if 1942<=f<1990:ar['restamp'](frame,'left')
 for nm,txt,pos in [('SIDI',SIDI,s_label),('HAY',HAY,h_label)]:
  st=states[nm]
  if st=='table':label(frame,txt,*pos,67,15,tilt=2)
  elif st=='sleeve':
   sh=ar['shoulders']['right'];wr=ar['wrists']['right']
   # A short shirt-coloured cuff follows actual right-arm world endpoints.
   # The paper is attached to that sleeve, not the face/torso or a parcel.
   va=np.array(wr)-np.array(sh);den=max(1.,float(np.linalg.norm(va)));v=va/den;normal=np.array((-v[1],v[0]));p0=np.array(sh)+v*7;p1=np.array(sh)+v*min(44,den*.8);d=ImageDraw.Draw(frame)
   pts=[tuple(p0+normal*7),tuple(p1+normal*7),tuple(p1-normal*7),tuple(p0-normal*7)]
   sc=factor(frame);d.polygon([xy(v,sc) for v in pts],fill=(49,149,124),outline=(34,89,67));line(d,[tuple(p1+normal*7),tuple(p1-normal*7)],sc,fill=(233,230,206),width=3)
   px,py=(p0+p1)/2
   label(frame,txt,px,py,49 if reveal else 39,16 if reveal else 13,tilt=-math.degrees(math.atan2(v[1],v[0])))
  elif st in ('amin-left','amin-right'):
   k=st.split('-')[1];g=ar['grips'][k];label(frame,txt,g[0],g[1]+3,86,23,tilt=-4);ar['restamp'](frame,k)
 if lifting:
  box(frame,cx,cy,cw,SIDI,True)
  if handoff is not None:cour['restamp'](frame,'left');cour['restamp'](frame,'right')
  if 'left' in ap.grips:ar['restamp'](frame,'left')
  if 'right' in hp.grips:hr['restamp'](frame,'right')

 # Deliberate wider coverage when actions happen, shot/reaction cues when talking.
 if 228<=f<259:x,y,z,l=(683+24*e(t,228/24,259/24),360,2.70,'motivated carton placement insert, time cut into work station')
 elif f<322:x,y,z,l=(735,358,1.02,'workplace parcel staging with greeting and apology')
 elif aid in ('establish','prepare-box-labels','carry-box-out','finished-orders') or id in ('D045','D062','D063'):x,y,z,l=(735,358,1.02,'warehouse teamwork wide')
 elif id=='D058' and not peeling:x,y,z,l=(947,297,1.30,'sticker visibly attached to sleeve')
 elif applying or peeling or (id=='D054' and t>T.a(id)+2.0) or id=='D059':x,y,z,l=(930,306,1.34,'label mix-up and correction insert')
 elif id in ('D060','D061'):x,y,z,l=(847,310,1.34,'real box hand contacts')
 elif sp=='hamza':x,y,z,l=(705,296,1.36,'Hamza practical reaction')
 else:x,y,z,l=(936,295,1.36,'Amin comic reaction')
 return camera(frame,x,y,z),{'shot':l,'cue':id,'box_a_error':math.dist(ar['grips']['left'],agp) if lifting and 'left' in ap.grips else None,'box_h_error':math.dist(hr['grips']['right'],hgp) if lifting and 'right' in hp.grips else None,'label_state':states,'backpack':'on-chair'}
