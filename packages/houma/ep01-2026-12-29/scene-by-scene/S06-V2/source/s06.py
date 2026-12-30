"""Last order, interrupted call, physically carried box, bag and closing farewell. Approved original art/timing."""
from work_common import *
from action_library import finite_depth_walk,ownership
from workshop_seat import draw_chair
from PIL import ImageEnhance
import s05 as lunch
from plate_repairs import street_cinema,street_vendor
from bike_stage import draw_bike,bike_grip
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
def outside(f):
 set_light(P,'amber');t=f/24;id=T.preceding(f)['id'];frame=stage(extcin)
 # Door closes from actual exterior: panel edge remains in Hamza's hand.
 # Same existing blue wood cutout, registered to visible threshold.
 close=e(f,968,992);sc=factor(frame);w=round(mix(63,189,close))
 tile=panel.resize((w*sc,438*sc),Image.Resampling.LANCZOS);frame.alpha_composite(tile,(567*sc,0))
 hx,hg,hh=567+w+76,480,345;ax,ag,ah=522,579,390
 hp=pose(T,'hamza',f,'sheepish' if id=='D085' else 'tracking',gaze=(-.8,.03),head=-2*T.q('D085',t))
 if f<993:
  grip(hp,'left',(567+w-5,282));hp.gaze=(-.6,.25)
  hx,hf=walk('hamza',706,832,hg,hh,t,968/24,992/24,False,.85);hp.feet=hf
 ap=pose(T,'amin',f,'sheepish' if id=='D084' else 'tracking',gaze=(.7,.02),head=2*T.q('D084',t))
 if f>=1138:
  u=e(f,1138,1150);ax,af=walk('amin',522,405,ag,ah,t,1147/24,1188/24,False,.95)
  ap.gaze=(mix(.7,-.95,u),.03);ap.head=-4*u;ap.lean=-3*u;ap.turn=-.78*u;ap.feet=af
 hr=actor(frame,extcin,'hamza',hx,hg,hh,hp);ar=actor(frame,extcin,'amin',ax,ag,ah,ap,bag_on=True)
 if f<993:hr['restamp'](frame,'left')
 return warm(camera(frame,640,350,1.0)),{'shot':'Hamza physically closes doorway then farewell' if f<994 else 'outside goodbye and directed departure','cue':id,'door_closed':close,'door_grip_error':math.dist(hr['grips']['left'],(567+w-5,282)) if f<993 else None,'bag':'shoulder'}
def render(f):
 t=f/24;q=T.preceding(f);id=q['id'];sp=SP.get(q['speaker']);act=T.action(f);aid=act['action'] if act else ''
 if f<24:
  set_light(P,'cafe');lunch.STAND=e(f,1,23)
  im,r=lunch.render(1236);return im,{'shot':'matched lunch end, rise to resume work','cue':id,'bag':'chair'}
 set_light(P,'amber')
 if f<38:return warm(camera(stage(work),235,307,1.52)),{'shot':'elapsed afternoon window cut','cue':id,'bag':'chair'}
 if f>=968:return outside(f)
 if 469<=f<559:
  frame=stage(road);street_vendor(frame,road);draw_bike(frame,696);g=bike_grip(696);gp=(679,264)
  p=pose(T,'taher',f,'sheepish',gaze=(-.6,.04),head=-2,grips={'right':gp,'left':g},wrist={'right':0,'left':-85},kinds={'right':'grip','left':'grip'})
  rr=actor(frame,road,'taher',760,520,390,p,True);phone(frame,(rr['grips']['right'][0]-3,rr['grips']['right'][1]-8),45,tilt=-7);rr['restamp'](frame,'right')
  return warm(camera(frame,817,352,1.37)),{'shot':'Taher answers from actual approved roadside cycle position','cue':id,'bikegrip_error':math.dist(rr['grips']['left'],g)}
 frame=stage(work);draw_chair(frame,330,540)
 ax,ag,ah=948,491,425;hx,hg,hh=680,510,427
 aq=sum(T.q(i,t) for i in ('D075','D077','D078','D080','D082'));hq=sum(T.q(i,t) for i in ('D076','D081','D083'))
 ae='sheepish' if id in ('D081','D082') else 'tracking';he='sheepish' if id in ('D081','D085') else 'tracking'
 ap=pose(T,'amin',f,ae,gaze=(-.65,.12),head=2.5*aq,lean=-1.8*aq,hands={'left':(ax-72-22*aq,ag-143-15*aq)},kinds={'left':'open'})
 hp=pose(T,'hamza',f,he,gaze=(.65,.15),head=-2*hq,lean=1.5*hq,hands={'right':(hx+65+23*hq,hg-137-15*hq)},kinds={'right':'open'})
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
 lifted=f>=844;released=f>=934;bagstate='chair';bagx,bagy=330,403
 if lifted:
  up=e(f,844,855);by-=22*up
  if f>=855:
   u=e(f,855,905);v=e(f,905,916);lo=e(f,916,932);bx=mix(833,555,u);bw=mix(143,110,u);by=mix(mix(301,365,u)+31*v,565-parcel.height*bw/parcel.width*.5,lo)
   if f<905:
    ax,ag,ah,af=finite_depth_walk(anchor,'amin',(948,491,425),(630,491,370),t,855/24,905/24,False,.85)
    hx,hg,hh,hf=finite_depth_walk(anchor,'hamza',(680,510,427),(455,510,370),t,855/24,905/24,False,.85)
   else:
    ax,ag,ah,af=finite_depth_walk(anchor,'amin',(630,491,370),(630,565,370),t,905/24,916/24,False,.85)
    hx,hg,hh,hf=finite_depth_walk(anchor,'hamza',(455,510,370),(455,565,370),t,905/24,916/24,False,.85)
   for n,x,g,h,fs in [('amin',ax,ag,ah,af),('hamza',hx,hg,hh,hf)]:
    if getattr(fs,'active',False):
     for k in list(fs):
      if k!=fs.support:
       a0=anchor(n,x,g,h,k)[1];fs[k]=(fs[k][0],a0+(fs[k][1]-a0)*.64)
   ap.feet=af;hp.feet=hf;ap.squat=.25*lo;hp.squat=.23*lo;ap.lean=-3*lo;hp.lean=3*lo
  ba=box_anchors(bx,by,bw)
  if not released:grip(ap,'left',ba['right']);grip(hp,'right',ba['left'])
  else:
   u=e(f,934,944);ap.squat*=1-u;hp.squat*=1-u
   if f>=940:
    hx,hg,hh,hf=finite_depth_walk(anchor,'hamza',(455,565,370),(700,392,270),t,940/24,968/24,False,.87);hp.feet=hf;hp.squat=0;hp.gaze=(.8,.05);hp.turn=.72
   ap.hands={'left':(ba['right'][0]+14*u,ba['right'][1]-33*u)};hp.hands={'right':(ba['left'][0]-12*u,ba['left'][1]-32*u)}
   # Amin retrieves his original bag from its chair, then an exterior
   # editorial cut covers the few steps through actual doorway.
   if f>=938:
    ax,ag,ah,af=finite_depth_walk(anchor,'amin',(630,565,370),(470,612,405),t,938/24,949/24,False,.80);ap.feet=af;ap.squat=0
   if f>=949:
    ap.hands['right']=(ax+56,ag-158)
    u=e(f,949,965);bagx=mix(330,401,u);bagy=mix(403,414,u);bagstate='hand' if f<966 else 'shoulder'
    if f<966:grip(ap,'left',(bagx,bagy+5))
 if bagstate=='chair':bag_at(frame,330,403)
 if released:box(frame,bx,by,bw,SIDI,False)
 hr=actor(frame,work,'hamza',hx,hg,hh,hp)
 ar=actor(frame,work,'amin',ax,ag,ah,ap,bag_on=bagstate=='shoulder');tablemask(frame)
 if f>=916:
  sc=factor(frame);shadow=Image.new('RGBA',frame.size);ImageDraw.Draw(shadow).ellipse(rect((bx-bw*.55,565-7,bx+bw*.55,565+6),sc),fill=(53,37,25,105));frame.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(4*sc)))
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
 if f>=811 or id in ('D075','D076','D077'):x,y,z,l=745,352,1.06,'last order wide and cooperative lift'
 elif id in ('D078','D080'):x,y,z,l=930,309,1.32,'Amin phone reply, mouth unobstructed'
 elif sp=='hamza':x,y,z,l=707,310,1.32,'Hamza reacts'
 else:x,y,z,l=930,310,1.32,'Amin responds'
 return warm(camera(frame,x,y,z)),{'shot':l,'cue':id,'bag':bagstate,'phone':phoneowner,'label':labelstate,'box_bottom':by+parcel.height*bw/parcel.width*.5,'support':'floor' if released else 'hands' if lifted else 'table','contacts':{**{'amin_'+k:math.dist(ar['grips'][k],v) for k,v in ap.grips.items()},**{'hamza_'+k:math.dist(hr['grips'][k],v) for k,v in hp.grips.items()}}}
