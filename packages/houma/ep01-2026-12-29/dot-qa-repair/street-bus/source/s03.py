"""Bus stop, inside, call and genuine parcel assistance D039-D044."""
from day_common import *
from plate_repairs import bus_cinema,rear_passengers
T=Timeline(3);set_light(P,'terrace');bus=bus_cinema();street=make_cinema('NEIGHBORHOOD-V54-LIVING-PLATE.png');door=make_cinema('work-source.png','cafe');stop=make_cinema('bus-src-000.png','street')
# Exact prior bus window mask; preserve seats, rails and perspective. Exterior
# advances continuously in one direction, never slides the passenger/seat layers.
base=Image.open(ART/'bus-clean.png').convert('RGBA').resize((W,H));mask=Image.new('L',(W,H));ImageDraw.Draw(mask).polygon([(95,42),(810,143),(808,274),(790,339),(95,403),(85,380),(84,65)],fill=255);mask=mask.filter(ImageFilter.GaussianBlur(.9));glass=base.crop((82,30,817,410)).resize((1000,440),Image.Resampling.BICUBIC)
from action_library import finite_depth_walk
stopbase=Image.open(ART/'bus-src-000.png').convert('RGBA');box=Image.open(ART/'parcel.png').convert('RGBA').resize((108,62),Image.Resampling.LANCZOS)
def propbox(frame,x,y):frame.alpha_composite(box,(round(x-box.width/2),round(y-box.height/2)))
def reminder(frame,text):
 # readable insert actual generic phone, no real company/app branding.
 d=ImageDraw.Draw(frame);d.rounded_rectangle((450,101,831,627),radius=33,fill=(33,29,27),outline=(90,71,51),width=6);d.rounded_rectangle((475,129,806,598),radius=19,fill=(221,224,199));d.rounded_rectangle((595,139,685,151),radius=6,fill=(69,90,82));font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';d.text((641,214),'08:48',font=ImageFont.truetype(font,47),fill=(50,66,70),anchor='mm')
 d.rounded_rectangle((499,279,780,408),radius=14,fill=(246,233,191));d.text((640,327),text,font=ImageFont.truetype(font,24),fill=(55,65,59),anchor='mm',direction='rtl',language='ar');d.text((640,374),'✓',font=ImageFont.truetype(font,25),fill=(65,115,79),anchor='mm')
 return frame.convert('RGB')
# Two depths of exterior scenery from the original painted route. Exclude the
# bus itself. Distinct projected rates for the stucco fronts and near posts.
from PIL import ImageOps,ImageEnhance
def route():
 shop=Image.open(ART/'NEIGHBORHOOD-V54-LIVING-PLATE.png').convert('RGB').resize((1280,720))
 block=stopbase.convert('RGB').resize((1280,720))
 wall=base.convert('RGB')
 seq=[(wall,(253,117,765,331)),(block,(0,104,402,496)),(shop,(539,24,1036,334)),(block,(339,177,787,435)),(shop,(0,68,319,520)),(wall,(259,114,731,328)),(block,(0,47,535,452)),(shop,(521,0,1193,336)),(block,(12,101,523,491))]
 route=Image.new('RGB',(9400,480),(144,96,62));pos=0
 for i,(src,b) in enumerate(seq):
  part=src.crop(b);w=round(480*part.width/part.height);part=part.resize((w,480),Image.Resampling.LANCZOS)
  if i>4:part=ImageOps.mirror(part)
  route.paste(part,(pos,0))
  if pos:
   d=ImageDraw.Draw(route);d.rectangle((pos-17,0,pos+21,480),fill='#b87958');d.rectangle((pos-14,0,pos-4,480),fill='#e7a873');d.rectangle((pos+16,0,pos+24,480),fill='#724535')
  pos+=w
 assert pos>5800
 return ImageEnhance.Color(route).enhance(.87).filter(ImageFilter.GaussianBlur(2.0))
STRIP=route()
GLASS=Image.new('L',(W,H));pen=ImageDraw.Draw(GLASS)
for pts in [[(103,39),(820,149),(819,265),(801,281),(784,339),(130,407),(102,402),(87,374),(87,67)],[(602,3),(716,43),(716,99),(597,77)],[(747,55),(813,78),(818,127),(747,112)],[(539,1),(577,4),(577,74),(378,44),(381,1)],[(883,93),(944,122),(944,163),(881,147)],[(882,165),(945,181),(945,266),(881,268)]]:
 pen.polygon(pts,fill=253)
GLASS=GLASS.filter(ImageFilter.GaussianBlur(.95))
def ride(f):
 t=(f-102)/24;dt=t
 if t<2:dt=.50*t+.125*t*t
 else:dt=t-.5
 dx=round(168*dt+9*math.sin(.9*t))
 frame=bus.start()
 w=STRIP.crop((dx,0,dx+1350,480));d=ImageDraw.Draw(w)
 for at in (1384,3410,6092,8840):
  x=at-dx*2.53
  if -80<x<1410:
   d.rectangle((x-25,0,x+25,480),fill='#86644d');d.rectangle((x-6,0,x+20,480),fill='#513831')
   d.rectangle((x-18,0,x-12,480),fill='#bb9970');d.rectangle((x-28,281,x+28,300),fill='#352c27')
 # Perspective shrinks the far end of each passing frontage. Keep all window
 # frames and vertical bars fixed in coach space.
 p=w.transform((980,425),Image.Transform.PERSPECTIVE,(.76,0,0,-.042,.795,45+2*math.sin(6*t),-.00042,0),Image.Resampling.BILINEAR)
 frame.paste(p,(0,0),GLASS.crop((0,0,980,425)))
 rear_passengers(frame,bus,t)
 return frame

def render(f):
 t=f/24;q=T.preceding(f);id=q['id'];act=T.action(f);aid=act['action'] if act else ''
 if t<T.a('D039'):
  # Preserved actual bus rear-side photograph, stationary curb/road. The actual
  # vertical door is visible on right side; open a perspective-matched slit on
  # its existing frame and let the queue approach it along sidewalk depth.
  frame=stop.start();d=ImageDraw.Draw(frame);op=e(t,.05,.8);doorpoly=[(1032,347),(1051,354),(1050,470),(1032,478)]
  openpoly=[(doorpoly[0][0],doorpoly[0][1]),(round(mix(1032,1051,op)),round(mix(347,354,op))),(round(mix(1032,1050,op)),round(mix(478,470,op))),(1032,478)]
  if op>.02:d.polygon(openpoly,fill=(29,39,39));d.line((1034,474,round(mix(1034,1048,op)),470),fill=(180,163,125),width=2)
  # Show one readable approach on the curb, then a motivated cut into
  # the bus as Amin reaches the doorway. No broad body mask can slice his
  # head or show legs physically outside the coach after his head has vanished.
  n='amin';xx,gg,hh,ft=finite_depth_walk(anchor,n,(1090,646,218),(1083,511,143),t,.32,4.18,True,.80)
  pp=pose(T,n,f,'side',gaze=(-.95,-.02),head=-2,feet=ft)
  actor(frame,stop,n,xx,gg,hh,pp,True)
  plantmask=Image.new('L',(W,H));pd=ImageDraw.Draw(plantmask)
  # Original front pot and leaves, not a rectangle covering available sidewalk.
  pd.polygon([(1127,542),(1207,542),(1210,558),(1201,569),(1205,586),(1199,632),(1188,654),(1135,657),(1123,642),(1119,607),(1120,579),(1122,560)],fill=255)
  # The foreground pot is closer to camera than the walking queue.
  pot=stopbase.copy();pot.putalpha(plantmask.filter(ImageFilter.GaussianBlur(.35)));frame.alpha_composite(pot)
  return camera(frame,1035 if t>1.45 else 895,435 if t>1.45 else 370,2.05 if t>1.45 else 1.10),{'shot':'stationary bus-side door, motivated cut as Amin approaches','cue':id,'door_open':op}
 if aid=='arrival-at-work':
  a=act['start_f']/24;b=act['end_f']/24;frame=door.start()
  # Door-to-work floor route clears the left edge of the counter. Finish
  # before the table brace; keep the shoes planted at the adjacent floor.
  xx,gg,hh,ft=finite_depth_walk(anchor,'amin',(652,456,258),(588,620,340),t,a,b-.20,True,.80)
  turn=e(t,b-.24,b-.05);ft=ft if turn<.6 else {'left':ft['right'],'right':ft['left']};p=pose(T,'amin',f,'side' if turn<.6 else 'happy',gaze=(-.8*(1-turn)+.62*turn,.03),head=2*turn,feet=ft)
  actor(frame,door,'amin',xx,gg,hh,p,True if turn<.6 else False)
  if f-act['start_f']<16:return reminder(frame,'08:48'),{'shot':'work arrival time','cue':id}
  return camera(frame,665,347,1.0),{'shot':'arrives on clear floor to left of worktable','cue':id}
 frame=ride(f)
 # The same passenger is seated with his parcel throughout the call.
 x=1112;g=658;h=427;rail=(1031,450);tilt=1.55*math.sin(t*1.38)+.8*math.sin(3.2*t);call=t<T.b('D043')+.2;helping=aid=='help-passenger-and-reminder';gp=(x+72,g-251+38*e(t,T.b("D043")-.38,T.b("D043")))
 a=487/24;v=e(t,a+.41,a+2.41);hold=e(t,a+.03,a+.6)*(1-e(t,a+2.38,a+3.21))
 xx=867+24*hold-8*v;yy=493-11*hold-4*math.sin(math.pi*v)
 contact=(xx+43,yy)
 passenger=pose(T,'hassan',f,'tracking' if v<.86 else 'happy',gaze=(.65,.37),head=5*hold-2.4*math.sin(t*1.21),lean=3*hold-.84*math.sin(t*1.38),squat=.006,grips={'right':(xx+45,yy+4),'left':(xx-45,yy+4)},wrist={'right':0,'left':0},kinds={'right':'grip','left':'grip'},feet={'left':(823,555),'right':(902,555)},knees={'left':(-.15,1),'right':(.15,1)})
 rr=actor(frame,bus,'hassan',862,567,330,passenger,shadow=False)
 propbox(frame,xx,yy);rr['restamp'](frame,'left');rr['restamp'](frame,'right')
 if helping:
  reach=e(t,a+.28,a+.79)*(1-e(t,a+2.35,a+3.09))
  hand=(mix(1031,contact[0],reach),mix(450,contact[1],reach))
  pp=pose(T,'amin',f,'tracking',gaze=(-.93,.74),head=-4*reach,lean=-9*reach,grips={'right':hand,'left':(1181,445+87*e(t,a,a+.74))},wrist={'right':75},kinds={'right':'grip'})
  ar=actor(frame,bus,'amin',x-17*reach,g,h,pp,True)
  if t<a+.84:
   panel=Image.new('RGBA',(W,H));phone(panel,(ar['grips']['left'][0]+1,ar['grips']['left'][1]-13),47,tilt=-7)
   line=round(ar['shoulders']['left'][1]+.070*h)
   panel.paste((0,0,0,0),(0,line,W,H));frame.alpha_composite(panel);ar['restamp'](frame,'left')
  if t>a+3.5:return reminder(frame,'دوز عند سي الطاهر'),{'shot':'writes private reminder','cue':id}
  return camera(frame,976,397,1.36),{'shot':'helps seated passenger clear doorway','cue':id,'shared':reach>.99,'residual':math.dist(ar['grips']['right'],hand),'other':max(math.dist(rr['grips']['left'],(xx-45,yy+4)),math.dist(rr['grips']['right'],(xx+45,yy+4)))}
 ap=pose(T,'amin',f,'tracking' if id not in ('D043','D044') else 'sheepish',gaze=(.58,.03) if id!='D044' else (-.32,.59),head=tilt,lean=tilt,shift=.006*math.sin(t*1.4),grips={'right':rail,'left':gp} if call else {'right':rail},wrist={'right':90,'left':0},kinds={'right':'grip','left':'grip'} if call else {'right':'grip'})
 ar=actor(frame,bus,'amin',x,g,h,ap,True)
 if call:phone(frame,(ar['grips']['left'][0]+1,ar['grips']['left'][1]-13),47,tilt=-7);ar['restamp'](frame,'left')
 if id in ('D040','D042'):x0,y,z=(788,359,1.18)
 elif id=='D044':x0,y,z=(1091,360,1.92)
 else:x0,y,z=(1024,385,1.54)
 return camera(frame,x0,y,z),{'shot':'phone call on bus' if call else 'private curiosity','cue':id,'rail_error':math.dist(ar['grips']['right'],rail)}
