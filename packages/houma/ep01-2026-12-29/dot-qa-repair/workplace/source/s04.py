"""Warehouse Monday: greeting, genuine label mix-up, sleeve correction, two-person lift D045–D063."""
from work_common import *
from action_library import finite_depth_walk,ownership
T=Timeline(4);set_light(P,'cafe');SIDI='سيدي مومن';HAY='الحي المحمدي'
@functools.lru_cache(maxsize=32)
def arrival_bag(h):
 return photo(ROOT/'arrival-bag.png').resize((round(.186*h),round(.24*h)),Image.Resampling.LANCZOS)
def arrival_actor(frame,cin,x,g,h,p):
 # Exact same source shoulder backpack and strap as the preceding S03.
 # Project pelvis within reach, using the same depth-walk correction.
 p=gait_pose(p,p.feet,'amin',x,g,h,False,anchor)
 if getattr(p.feet,'active',False) and p.feet.start[1]!=p.feet.end[1]:
  v=P.R.attach('amin');sc=h/P.R.ground_local('amin')
  for side in ('left','right'):
   mid=np.array(v['knee_'+side]);hp=np.array(v['hip_'+side]);ank=np.array(v['ankle_'+side]);limit=(np.linalg.norm(hp-mid)+np.linalg.norm(mid-ank))*sc*.998
   tx,ty=p.feet[side];hx=x+sc*(hp[0]-P.R.MAN['characters']['amin']['front']['neck'][0])+p.shift*h;hy=g+sc*(hp[1]-P.R.ground_local('amin'))
   p.squat=max(p.squat,(ty-hy-math.sqrt(max(0,limit**2-(tx-hx)**2))+.45)/h)
  p.hip_roll=0.
 im=Image.new('RGBA',(W,H));r=P.draw_actor(im,'amin',x,g,h,p,False);gait_receipt('amin',p,r)
 sx,sy=r['shoulders']['left'];layer=Image.new('RGBA',im.size);z=arrival_bag(round(h));px=sx-.037*h;py=sy-h*.035
 layer.alpha_composite(z,(round(px-z.width*.5),round(py)));layer.alpha_composite(im);im=layer
 v=ImageDraw.Draw(im);d=-1;points=[(sx+d*h*.04,sy),(sx-d*h*.038,sy-.012*h),(sx-d*h*.066,sy+.079*h),(sx-d*h*.051,sy+.128*h),(sx+d*h*.016,sy+.148*h)]
 v.line(points,fill=(28,44,43),width=max(2,round(h*.02)),joint='curve');v.line(points,fill=(98,117,100),width=max(1,round(h*.006)),joint='curve')
 bb=im.getbbox()
 if bb:cin.actor(frame,im.crop(bb),(bb[0],bb[1]),feet=[(v[0],v[1]+h*.014) for v in r['ankles'].values()],shadow=.85,wrap=.31)
 return r
def render(f):
 t=f/24;q=T.preceding(f);id=q['id'];sp=SP.get(q['speaker']);act=T.action(f);aid=act['action'] if act else ''
 frame=work.start()
 if f>=150:worker_bg(frame,t)
 if t>=T.a('D051') and f<1797:supplier(frame,t)
 # Match exact final S03 pose and camera. Amin walks only in the clear
 # left aisle. Last two steps behind the counter are ellipsed by a motivated
 # cut to Hamza actually staging the first parcel, rather than drawing feet
 # through the tabletop brace or sliding atop furniture.
 if f<34:
  ax,ag,ah,af=finite_depth_walk(anchor,'amin',(588,620,340),(615,506,320),t,0,33/24,False,.85)
  ap=pose(T,'amin',f,'happy',gaze=(.62,.03),head=2,feet=af)
  ar=arrival_actor(frame,work,ax,ag,ah,ap)
  return camera(frame,665,347,1.0),{'shot':'Amin continues from preceding scene on clear left aisle, shoulder bag','cue':id,'arrival_ground':ag,'ankles':ar['ankles'],'backpack':'shoulder'}
 # During insert Amin is off-camera stowing the bag. On greeting cut he
 # is visibly behind the real countertop with no foreground feet showing.
 ax,ag,ah=948,491,425;hx,hg,hh=680,510,427;af={};hf={}
 # Box positions and label states are coherent through all shots.
 bx1,by1,bw1=829,323,143;bx2,by2,bw2=1100,312,128
 # Two visible paper strips, one physical location per strip, all the time.
 bad=900<=f<1380;correct=f>=1420
 states={'SIDI':'not-issued','HAY':'not-issued'}
 if f>=542:states={'SIDI':'table','HAY':'table'}
 if f>=860:states['HAY']='amin-left'
 if f>=875:states['SIDI']='amin-right'
 if f>=898:states['HAY']='box1'
 if f>=896:states['SIDI']='sleeve'
 if f>=1362:states['HAY']='amin-left'
 if f>=1380:states['HAY']='box2'
 if f>=1383:states['SIDI']='amin-left'
 if f>=1420:states['SIDI']='box1'
 aex='sheepish' if id in ('D047','D054','D055','D056','D057','D058') else 'happy' if id in ('D045','D049','D055','D059','D063') else 'tracking'
 he='happy' if id in ('D046','D048','D056','D063') else 'deadpan' if id in ('D050','D054','D058','D060') else 'tracking'
 aq=T.q('D047',t)+T.q('D049',t)+T.q('D051',t)+T.q('D055',t)+T.q('D057',t)+T.q('D059',t)+T.q('D061',t)+T.q('D063',t)
 hq=T.q('D046',t)+T.q('D052',t)+T.q('D054',t)+T.q('D058',t)+T.q('D060',t)+T.q('D062',t)
 ap=pose(T,'amin',f,aex,gaze=(-.62,.4 if bad or id in ('D057','D058','D059') else .02),head=3*aq,lean=-2*aq,hands={'left':(ax-70-25*aq,ag-128-50*aq)},kinds={'left':'open'},feet=af)
 hp=pose(T,'hamza',f,he,gaze=(.64,.46 if id in ('D052','D054','D058','D060') else .03),head=-3*hq,lean=2*hq,hands={'right':(hx+65+39*hq,hg-137-54*hq)},kinds={'right':'open'},feet=hf)
 # Hamza already holds the first parcel on the motivated cut (before
 # dialogue starts); one continuous path takes it to the bench.
 if f<95:
  u=e(t,34/24,95/24);bx1,by1=mix(742,829,u),mix(350,323,u);hp.grips['right']=box_anchors(bx1,by1,bw1)['left'];hp.kinds['right']='grip';hp.wrist['right']=0
 if f<150:
  u=e(t,101/24,150/24);bx2,by2=mix(1152,1100,u),mix(262,312,u)
  if f>=101:ap.grips['right']=box_anchors(bx2,by2,bw2)['left'];ap.kinds['right']='grip';ap.wrist['right']=0
 applying=860<=f<900;peeling=1362<=f<1424
 reveal=id=='D058' or peeling
 if reveal:ap.hands['right']=(ax+1,ag-186);ap.kinds['right']='fist'
 h_label=(978,367);s_label=(907,367)
 def frontpos(x,y,w):
  return(x-4,y+parcel.height*w/parcel.width*.19)
 b1pos=frontpos(bx1,by1,bw1);b2pos=frontpos(bx2,by2,bw2)
 if states['HAY']=='amin-left':
  if f<900:lp=ownership(t,860/24,898/24,h_label,b1pos)[0]
  else:lp=ownership(t,1362/24,1380/24,b1pos,b2pos)[0]
  ap.grips['left']=lp;ap.kinds['left']='grip';ap.wrist['left']=0
 if states['SIDI']=='amin-right':
  rp=ownership(t,875/24,896/24,s_label,(ax+1,ag-186))[0];ap.grips['right']=rp;ap.kinds['right']='grip';ap.wrist['right']=0
 if states['SIDI']=='amin-left':
  lp=ownership(t,1383/24,1420/24,(ax+1,ag-186),b1pos)[0];ap.grips['left']=lp;ap.kinds['left']='grip';ap.wrist['left']=0
 # Two-person actual lift: palms at opposite box anchors; carry changes world
 # position and planted steps during exact action gap after spoken count.
 lifting=id in ('D060','D061','D062') or aid=='carry-box-out';carry=aid=='carry-box-out';handoff=None;liftactive=id=='D062' and t>T.b('D062')-1.4 or carry
 if lifting:
  cx=837;cy=313;cw=166
  if liftactive:lift=e(t,T.b('D062')-1.4,T.b('D062')+.1);cy-=30*lift
  if carry:
   a=act['start_f']/24;b=act['end_f']/24;u=e(t,a,b);cx=mix(837,740,u);cy=mix(283,348,u);cw=mix(166,126,u);ax,af=walk('amin',948,856,ag,ah,t,a,b,False,.84);hx,hf=walk('hamza',680,614,hg,hh,t,a,b,False,.85);ap.feet=af;hp.feet=hf
  ba=box_anchors(cx,cy,cw)
  if carry and t>=a+2.30:
   # Arrival at the doorway gives the waiting courier legitimate ownership.
   # She takes the same rigid box from both lower anchors before they release.
   hhandoff=e(t,a+2.30,a+2.85);handoff=hhandoff
  # Before correction he reaches tape, then both actual bottom edge contacts.
  agp=ba['top'] if id=='D060' and t<T.a('D060')+1.2 else ba['right'];hgp=ba['left'];ap.grips={'left':agp};ap.wrist={'left':0};ap.kinds={'left':'grip'};hp.grips={'right':hgp};hp.wrist={'right':0};hp.kinds={'right':'grip'}
 else:agp=hgp=None
 if handoff is not None:
  cp=pose(T,'souad',f,'tracking',gaze=(.05,.52),grips={'left':ba['left'],'right':ba['right']},wrist={'left':0,'right':0},kinds={'left':'grip','right':'grip'})
  cour=actor(frame,work,'souad',cx,ag+1,330,cp)
  if handoff>.82:
   ap.grips={};ap.hands={'left':(ax-66,ag-140)};hp.grips={};hp.hands={'right':(hx+65,hg-140)}
 if 1874<=f<1931:
  u=e(t,1874/24,1931/24);xx,gg,hh2,feet=finite_depth_walk(anchor,'souad',(740,492,330),(736,367,136),t,1874/24,1931/24,False,.88)
  cy2=mix(348,313,u);cw2=mix(126,57,u);a2=box_anchors(xx,cy2,cw2);cp=pose(T,'souad',f,'tracking',gaze=(.02,.25),feet=feet,grips={'left':a2['left'],'right':a2['right']},wrist={'left':0,'right':0},kinds={'left':'grip','right':'grip'})
  rr=actor(frame,work,'souad',xx,gg,hh2,cp);box(frame,xx,cy2,cw2,SIDI,True);rr['restamp'](frame,'left');rr['restamp'](frame,'right')
 hr=actor(frame,work,'hamza',hx,hg,hh,hp)
 if 34<=f<46:
  # Close insert excludes Amin entirely while he gets behind the bench.
  tablemask(frame);box(frame,bx1,by1,bw1);hr['restamp'](frame,'right')
  return camera(frame,738,335,1.84),{'shot':'motivated insert Hamza carries first parcel; Amin stows bag off-camera','cue':id,'backpack':'stowing-off-camera'}
 ar=actor(frame,work,'amin',ax,ag,ah,ap);tablemask(frame)
 # Every label is stamped exactly once at its current owner. No duplicate tabletop copy.
 done=t>=T.b('D062')+3.2
 if not done and not lifting:box(frame,bx1,by1,bw1,HAY if states['HAY']=='box1' else SIDI if states['SIDI']=='box1' else None,correct)
 box(frame,bx2,by2,bw2,HAY if states['HAY']=='box2' else None,correct)
 tape(frame,1030,357)
 if f<95:hr['restamp'](frame,'right')
 if 101<=f<150:ar['restamp'](frame,'right')
 for nm,txt,pos in [('SIDI',SIDI,s_label),('HAY',HAY,h_label)]:
  st=states[nm]
  if st=='table':label(frame,txt,*pos,93,24,tilt=3)
  elif st=='sleeve':
   sh=ar['shoulders']['right'];wr=ar['wrists']['right'];px=wr[0] if reveal else mix(sh[0],wr[0],.45);py=wr[1] if reveal else mix(sh[1],wr[1],.45)
   label(frame,txt,px,py,83 if reveal else 53,24 if reveal else 16,tilt=-10)
  elif st in ('amin-left','amin-right'):
   k=st.split('-')[1];g=ar['grips'][k];label(frame,txt,g[0],g[1]+3,86,23,tilt=-4);ar['restamp'](frame,k)
 if lifting:
  box(frame,cx,cy,cw,SIDI,True)
  if handoff is not None:cour['restamp'](frame,'left');cour['restamp'](frame,'right')
  if 'left' in ap.grips:ar['restamp'](frame,'left')
  if 'right' in hp.grips:hr['restamp'](frame,'right')
 if done:
  label(frame,'✓',854,354,60,31,check=True)
 # Deliberate wider coverage when actions happen, shot/reaction cues when talking.
 if f<150:x,y,z,l=(665,347,1.0,'after insert, Amin greets Hamza behind bench; parcels staged')
 elif aid in ('establish','prepare-box-labels','carry-box-out','finished-orders') or id in ('D045','D062','D063'):x,y,z,l=(735,358,1.02,'warehouse teamwork wide')
 elif id=='D058' and not peeling:x,y,z,l=(1030,320,1.88,'sticker visibly attached to sleeve')
 elif applying or peeling or (id=='D054' and t>T.a(id)+2.0) or id=='D059':x,y,z,l=(952,350,1.53,'label mix-up and correction insert')
 elif id in ('D060','D061'):x,y,z,l=(847,340,1.40,'real box hand contacts')
 elif sp=='hamza':x,y,z,l=(681,314,1.90,'Hamza practical reaction')
 else:x,y,z,l=(950,290,1.83,'Amin comic reaction')
 return camera(frame,x,y,z),{'shot':l,'cue':id,'box_a_error':math.dist(ar['grips']['left'],agp) if lifting and 'left' in ap.grips else None,'box_h_error':math.dist(hr['grips']['right'],hgp) if lifting and 'right' in hp.grips else None,'label_state':states,'backpack':'stowed-under-counter'}
