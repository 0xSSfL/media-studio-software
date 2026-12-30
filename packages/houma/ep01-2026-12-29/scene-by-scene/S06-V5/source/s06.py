"""Last order, interrupted call, physically carried box, bag and closing farewell. Approved original art/timing."""
from work_common import *
from action_library import finite_depth_walk,finite_walk,ownership
from workshop_seat import draw_chair
from PIL import ImageEnhance
import s05 as lunch
from plate_repairs import street_cinema,street_vendor
from bike_stage import draw_bike,bike_grip
from doorway_direction import rear_actor,composed_path,directional_path,restrained_pose
T=Timeline(6);SIDI='سيدي مومن';road=street_cinema()
ext=Image.open(ART/'work-exterior.png').convert('RGBA');extcin=CinemaFrame(ext,preset='street',light=(-.7,-1),grain=.20)
panel=Image.open(ART/'door-closed.png').convert('RGBA').crop((145,0,705,720)).resize((189,438),Image.Resampling.LANCZOS)
def warm(frame):
 im=frame.convert('RGB');im=ImageEnhance.Brightness(im).enhance(.91);r,g,b=im.split();return Image.merge('RGB',(r.point(lambda v:min(255,round(v*1.04))),g,b.point(lambda v:round(v*.91))))
def bag_at(frame,x,y):
 sc=factor(frame);p=lunch.bag_tile(sc);frame.alpha_composite(p,(round(x*sc-p.width/2),round(y*sc)))
def grip(p,k,pos,angle=0):
 p.grips[k]=pos;p.kinds[k]='grip';p.wrist[k]=angle
def flat_phone(frame,x,y,ring=False,raise_u=0.):
 # Project the black phone as a shallow quadrilateral on the actual wood;
 # slight visible side thickness and contact shadow make its support clear.
 sc=factor(frame);d=ImageDraw.Draw(frame);u=max(0,min(1,raise_u))
 flat=[(-30,-10),(-8,-16),(31,5),(8,12)]
 upright=[(-14,-23),(15,-21),(16,23),(-13,24)]
 pts=[(x+mix(a[0],b[0],u),y+mix(a[1],b[1],u)) for a,b in zip(flat,upright)]
 if u<.5:
  sh=Image.new('RGBA',frame.size);sd=ImageDraw.Draw(sh);sd.polygon([xy((p[0]+2,p[1]+3),sc) for p in pts],fill=(50,33,25,95));frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2*sc)));d=ImageDraw.Draw(frame)
 d.polygon([xy((p[0],p[1]+2*(1-u)),sc) for p in pts],fill=(48,36,28))
 d.polygon([xy(p,sc) for p in pts],fill=(34,28,27),outline=(125,94,71),width=2*sc)
 ctr=(x,y);inside=[(mix(p[0],x,.12),mix(p[1],y,.12)) for p in pts]
 d.polygon([xy(p,sc) for p in inside],fill=(25,52,62))
 if ring:d.text(xy((x,y),sc),'Si Taher',font=ImageFont.truetype(FONT,10*sc),anchor='mm',fill=(229,239,230))
def flat_slip(frame,x,y):
 # Same one label, actually lying on the tabletop plane rather than
 # floating by the cabinet. Tiny offset contact shadow and foreshortening.
 sc=factor(frame);d=ImageDraw.Draw(frame)
 d.polygon([xy(p,sc) for p in [(x-36,y-3),(x+28,y-8),(x+36,y+4),(x-28,y+10)]],fill=(105,79,48,130))
 im=labelpic(SIDI,72*sc,20*sc).resize((72*sc,13*sc),Image.Resampling.LANCZOS).rotate(5,Image.Resampling.BICUBIC,expand=True)
 frame.alpha_composite(im,(round(x*sc-im.width/2),round(y*sc-im.height/2)))
# V3 pace: no time-stretch or duplicate frames; reauthor actual movements.
SHIFT=186;END=1410
LIFT0,LIFT1=844,861
CARRY0,CARRY1=861,920
STORE0,STORE1,RELEASE=920,942,944
AMIN_TURN0,AMIN_TURN1=944,964
BAG_WALK0,BAG_WALK1,BAG_GRAB,BAG_SHOULDER=964,1000,1000,1028
EXIT0,EXIT1=1028,1116
HAMZA_WALK0,HAMZA_WALK1=1070,1116
OUTSIDE0,OUTSIDE_WALK1=1116,1136
DOOR0,DOOR1=1136,1176
FAREWELL0=1180;FAREWELL_END=1324
DEPART0,DEPART1=1336,1402
def quiet_feet(n,x,g,h,feet):
 # Respect recorded planted support. Lower only the airborne swing and
 # reduce excessive crouch/lean responsible for the old zigzag run look.
 if getattr(feet,'active',False):
  feet.squat=.008;feet.lean*=.64
  for k in list(feet):
   if k!=feet.support:
    a0=anchor(n,x,g,h,k)[1];feet[k]=(feet[k][0],a0+(feet[k][1]-a0)*.53)
 return feet
def outside(f):
 set_light(P,'amber');t=f/24;vf=993 if f<FAREWELL0 else f-SHIFT
 id=T.preceding(vf)['id'];frame=stage(extcin)
 close=e(f,DOOR0,DOOR1);sc=factor(frame);w=round(mix(63,189,close))
 tile=panel.resize((w*sc,438*sc),Image.Resampling.LANCZOS);frame.alpha_composite(tile,(567*sc,0))
 hx,hg,hh=815,480,345;ax,ag,ah=522,579,390
 hp=pose(T,'hamza',vf,'sheepish' if id=='D085' else 'tracking',gaze=(-.8,.03),head=-2*T.q('D085',vf/24))
 if f<DOOR0:
  # Amin is already on the pavement; Hamza alone now crosses the step.
  hx,hg,hh,hf=finite_depth_walk(anchor,'hamza',(700,425,315),(706,480,345),t,OUTSIDE0/24,OUTSIDE_WALK1/24,False,1.04,steady=True)
  hp.feet=quiet_feet('hamza',hx,hg,hh,hf);hp.gaze=(-.62,.08);hp.turn=-.25
 elif f<DOOR1+1:
  grip(hp,'left',(567+w-5,282));hp.gaze=(-.6,.25);hp.turn=-.35
  hx,hf=finite_walk(anchor,'hamza',706,815,hg,hh,t,DOOR0/24,DOOR1/24,False,.98,steady=True);hp.feet=quiet_feet('hamza',hx,hg,hh,hf)
 ap=pose(T,'amin',vf,'sheepish' if id=='D084' else 'tracking',gaze=(.7,.02),head=2*T.q('D084',vf/24))
 if f>=FAREWELL_END:
  u=e(f,FAREWELL_END,DEPART0);ax,ag,ah,af=directional_path('amin',(522,579,390),(642,650,406),t,DEPART0/24,DEPART1/24,.105)
  ap.gaze=(mix(.7,.92,u),.25*u);ap.head=3*u;ap.lean=1.5*u;ap.turn=.68*u
  restrained_pose('amin',ap,ax,ag,ah,af,1)
  ap.hands['left']=(ax-48*ah/390,ag-160*ah/390);ap.kinds['left']='open'
  # Keep eyes directed toward destination through the settled end pose.
 hr=actor(frame,extcin,'hamza',hx,hg,hh,hp);ar=actor(frame,extcin,'amin',ax,ag,ah,ap,bag_on=True)
 if DOOR0<=f<DOOR1+1:hr['restamp'](frame,'left')
 return warm(camera(frame,640,350,1.0)),{'shot':'human door close' if f<FAREWELL0 else 'farewell / deliberate planted departure','cue':id,'voice_frame':vf,'door_closed':close,'door_grip_error':math.dist(hr['grips']['left'],(567+w-5,282)) if DOOR0<=f<DOOR1+1 else None,'bag':'shoulder','amin_root':[ax,ag,ah],'hamza_root':[hx,hg,hh]}
def render(f):
 t=f/24;vf=min(f,993);q=T.preceding(vf);id=q['id'];sp=SP.get(q['speaker']);act=T.action(vf);aid=act['action'] if act else ''
 if f<24:
  set_light(P,'cafe');lunch.STAND=e(f,1,23)
  im,r=lunch.render(1236);return im,{'shot':'matched lunch end, rise to resume work','cue':id,'bag':'chair'}
 set_light(P,'amber')
 if f<38:return warm(camera(stage(work),235,307,1.52)),{'shot':'elapsed afternoon window cut','cue':id,'bag':'chair'}
 if f>=OUTSIDE0:return outside(f)
 if 469<=f<559:
  frame=stage(road);street_vendor(frame,road);draw_bike(frame,696);g=bike_grip(696);gp=(679,264)
  p=pose(T,'taher',f,'sheepish',gaze=(-.6,.04),head=-2,grips={'right':gp,'left':g},wrist={'right':0,'left':-85},kinds={'right':'grip','left':'grip'})
  rr=actor(frame,road,'taher',760,520,390,p,True);phone(frame,(rr['grips']['right'][0]-3,rr['grips']['right'][1]-8),45,tilt=-7);rr['restamp'](frame,'right')
  return warm(camera(frame,817,352,1.37)),{'shot':'Taher answers from actual approved roadside cycle position','cue':id,'bikegrip_error':math.dist(rr['grips']['left'],g)}
 frame=stage(work);draw_chair(frame,330,540)
 ax,ag,ah=948,491,425;hx,hg,hh=680,510,427
 aq=sum(T.q(i,t) for i in ('D075','D077','D078','D080','D082'));hq=sum(T.q(i,t) for i in ('D076','D081','D083'))
 ae='sheepish' if id in ('D081','D082') else 'tracking';he='sheepish' if id in ('D081','D085') else 'tracking'
 ap=pose(T,'amin',vf,ae,gaze=(-.65,.12),head=2.5*aq,lean=-1.8*aq,hands={'left':(ax-72-22*aq,ag-143-15*aq)},kinds={'left':'open'})
 hp=pose(T,'hamza',vf,he,gaze=(.65,.15),head=-2*hq,lean=1.5*hq,hands={'right':(hx+65+23*hq,hg-137-15*hq)},kinds={'right':'open'})
 bx,by,bw=833,323,143;labelstate='table';placed=f>=842
 # Visible table phone established at afternoon cut; ring, reach, actual
 # ear contact, lower and return to pocket. One single physical object.
 phx,phy=986,357;phoneowner='table'
 if 327<=f<341:
  # Same compact black device, actual tabletop close-up rather than magic.
  pass
 elif 341<=f<368:
  u=e(f,341,368);phx=mix(986,1053,u);phy=mix(357,228,u);phoneowner='amin-right';grip(ap,'right',(phx,phy+11));ap.gaze=(.35,.25*(1-u))
 elif 368<=f<633:
  phx,phy=1053,228;phoneowner='amin-right';grip(ap,'right',(phx,phy+11));ap.gaze=(.37,.02);ap.head=1.2
 elif 633<=f<653:
  u=e(f,633,646);v=e(f,646,653);phx=mix(1053,981,u);phy=mix(228,322,u)+29*v;phoneowner='amin-right';grip(ap,'right',(phx,phy+mix(11,-12,v)));ap.gaze=(.3,.4*u)
 elif f>=653:phoneowner='pocket'
 if 336<=f<341:ap.hands['right']=(986,368);ap.kinds['right']='open'
 # The unprinted final carton is already on the bench after elapsed work.
 # One label is visibly on the wooden bench, then grasped after interruption.
 sx,sy=1045,366
 if 780<=f<812:
  u=e(f,780,812);lp=(mix(sx,945,u),mix(sy,337,u));grip(ap,'right',lp);labelstate='amin-right'
 elif 812<=f<842:
  target=(bx-4,by+parcel.height*bw/parcel.width*.19);lp=ownership(t,812/24,842/24,(945,337),target)[0];grip(ap,'left',lp);labelstate='amin-left'
 elif placed:labelstate='box'
 # Shared lift starts after label. Carry to floor beside, not across doorway.
 lifted=f>=LIFT0;released=f>=RELEASE;bagstate='chair';bagx,bagy=330,403
 # The actual empty right-hand cabinet front/top contact beside the metal case is y282,
 # x1028–1160. Keep the carton on that sturdy surface, not on the floor.
 if lifted:
  up=e(f,LIFT0,LIFT1);by-=22*up
  if f>=CARRY0:
   u=e(f,CARRY0,CARRY1);shelf=e(f,STORE0,STORE1);bx=mix(833,1085,u);bw=mix(143,110,u)
   by=mix(mix(301,253,u),282-parcel.height*bw/parcel.width*.5,shelf)
   ax,ag,ah,af=finite_depth_walk(anchor,'amin',(948,491,425),(1195,437,335),t,CARRY0/24,CARRY1/24,False,1.06,stride=.15)
   hx,hg,hh,hf=finite_depth_walk(anchor,'hamza',(680,510,427),(960,455,345),t,(CARRY0+3)/24,CARRY1/24,False,.94,stride=.15)
   ap.feet=quiet_feet('amin',ax,ag,ah,af);hp.feet=quiet_feet('hamza',hx,hg,hh,hf)
   ap.gaze=(.58,.23);hp.gaze=(.82,.24);ap.turn=.43;hp.turn=.55
  ba=box_anchors(bx,by,bw)
  if not released:grip(ap,'left',ba['right']);grip(hp,'right',ba['left'])
  else:
   # One single carton remains on the correct raised cabinet. Amin leaves
   # first; Hamza waits by the stored order until Amin heads for the exit.
   u=e(f,RELEASE,RELEASE+7)
   ap.hands={'left':(ba['right'][0]+18*u,ba['right'][1]+26*u)};hp.hands={'right':(ba['left'][0]-18*u,ba['left'][1]+27*u)}
   if AMIN_TURN0<=f<AMIN_TURN1:
    ax,ag,ah,af=finite_depth_walk(anchor,'amin',(1195,437,335),(1140,475,380),t,(AMIN_TURN0+3)/24,AMIN_TURN1/24,False,1.01,stride=.15)
    ap.feet=quiet_feet('amin',ax,ag,ah,af);ap.gaze=(-.95,.04);ap.turn=-.63;ap.hands={};ap.kinds={}
   elif BAG_WALK0<=f<BAG_WALK1:
    # Motivated closer left-aisle cut covers the middle of his walk, in
    # the same direction and stage; no same-shot actor teleportation.
    ax,ag,ah,af=finite_depth_walk(anchor,'amin',(600,565,385),(470,612,405),t,BAG_WALK0/24,BAG_WALK1/24,False,1.06,stride=.15)
    ap.feet=quiet_feet('amin',ax,ag,ah,af);ap.gaze=(-.91,.23);ap.turn=-.57;ap.hands={};ap.kinds={}
   elif BAG_GRAB<=f<BAG_SHOULDER:
    ax,ag,ah=470,612,405;ap.feet={};ap.gaze=(-.7,.27);ap.turn=-.35
    u=e(f,BAG_GRAB,BAG_SHOULDER);bagx=mix(330,401,u);bagy=mix(403,414,u);bagstate='hand';ap.hands={'right':(ax+56,ag-158)};grip(ap,'left',(bagx,bagy+5))
   elif f>=EXIT0:
    # Amin is the first person physically crossing the doorway. Hamza
    # remains inside by cabinet, then follows AFTER Amin is on the way.
    bagstate='shoulder';ax,ag,ah,af=composed_path('amin',(470,612,405),(607,478,310),(711,404,255),t,EXIT0/24,1071/24,EXIT1/24)
    restrained_pose('amin',ap,ax,ag,ah,af,1);ap.gaze=(0,0);ap.head=2;ap.turn=.25;ap.hands={'left':(ax-48*ah/405,ag-160*ah/405)};ap.kinds={'left':'open'}
    if f>=HAMZA_WALK0:
     hx,hg,hh,hf=finite_depth_walk(anchor,'hamza',(960,455,345),(856,450,315),t,HAMZA_WALK0/24,HAMZA_WALK1/24,False,1.04,stride=.15,steady=True)
     hp.feet=quiet_feet('hamza',hx,hg,hh,hf);hp.gaze=(-.85,.05);hp.turn=-.65;hp.hands={};hp.kinds={}
 if bagstate=='chair':bag_at(frame,330,403)
 if released:
  sc=factor(frame);sh=Image.new('RGBA',frame.size);ImageDraw.Draw(sh).ellipse(rect((bx-bw*.47,279,bx+bw*.47,284),sc),fill=(55,37,25,95));frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2*sc)))
  box(frame,bx,by,bw,SIDI,False)
 if f>=EXIT0 and ag<hg:
  # Amin is farther through the doorway; Hamza remains foreground/inside.
  ar=rear_actor(frame,work,ax,ag,ah,ap);hr=actor(frame,work,'hamza',hx,hg,hh,hp)
 else:
  hr=actor(frame,work,'hamza',hx,hg,hh,hp);ar=rear_actor(frame,work,ax,ag,ah,ap) if f>=EXIT0 else actor(frame,work,'amin',ax,ag,ah,ap,bag_on=bagstate=='shoulder')
 tablemask(frame)
 if not released:box(frame,bx,by,bw,SIDI if placed else None,False)
 if labelstate=='table':flat_slip(frame,sx,sy)
 elif labelstate in ('amin-right','amin-left'):
  k=labelstate.split('-')[1];u=e(f,780,790);label(frame,SIDI,*ar['grips'][k],round(mix(72,81,u)),round(mix(13,20,u)),tilt=mix(5,-3,u));(ar['restamp_arm'] if f<812 else ar['restamp'])(frame,k)
 if phoneowner=='table':flat_phone(frame,phx,phy,ring=327<=f<341)
 elif phoneowner=='amin-right':
  if 341<=f<351:flat_phone(frame,phx,phy,raise_u=e(f,341,351))
  elif 646<=f<653:
   layer=Image.new('RGBA',frame.size);phone(layer,(phx,phy),48,tilt=-8);layer.paste((0,0,0,0),rect((0,333,W,H),factor(frame)));frame.alpha_composite(layer)
  else:phone(frame,(phx,phy),48,tilt=-8)
  (ar['restamp_arm'] if 341<=f<358 else ar['restamp'])(frame,'right')
 if lifted and not released:ar['restamp'](frame,'left');hr['restamp'](frame,'right')
 if bagstate=='hand':bag_at(frame,bagx,bagy);ar['restamp'](frame,'left')

 # Clear incoming phone cut from already-visible prop; phone return remains
 # on the same world stage without a disappearing device.
 if 327<=f<341:return warm(Image.open(ART/'phone-source.png').resize((W,H))),{'shot':'motivated incoming call insert','cue':id,'phone':'table','bag':bagstate}
 if BAG_WALK0<=f<BAG_SHOULDER:x,y,z,l=410,390,1.55,'motivated closer left aisle / bag retrieval'
 elif f>=EXIT0:x,y,z,l=745,352,1.06,'Amin crosses doorway first, Hamza follows'
 elif CARRY0<=f<AMIN_TURN1:x,y,z,l=890,325,1.12,'shared carry to raised empty cabinet'
 elif f>=811 or id in ('D075','D076','D077'):x,y,z,l=745,352,1.06,'last order wide and cooperative lift'
 elif id in ('D078','D080'):x,y,z,l=930,309,1.32,'Amin phone reply, mouth unobstructed'
 elif sp=='hamza':x,y,z,l=707,310,1.32,'Hamza reacts'
 else:x,y,z,l=930,310,1.32,'Amin responds'
 return warm(camera(frame,x,y,z)),{'shot':l,'cue':id,'bag':bagstate,'phone':phoneowner,'label':labelstate,'box_bottom':by+parcel.height*bw/parcel.width*.5,'support':'cabinet' if released else 'hands' if lifted else 'table','voice_frame':vf,'amin_root':[ax,ag,ah],'hamza_root':[hx,hg,hh],'contacts':{**{'amin_'+k:math.dist(ar['grips'][k],v) for k,v in ap.grips.items()},**{'hamza_'+k:math.dist(hr['grips'][k],v) for k,v in hp.grips.items()}}}
