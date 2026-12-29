"""Bus stop, inside, call and genuine parcel assistance D039-D044."""
from day_common import *
T=Timeline(3);set_light(P,'terrace');bus=make_cinema('bus-clean.png','neutral');street=make_cinema('NEIGHBORHOOD-V54-LIVING-PLATE.png');door=make_cinema('work-source.png','cafe');stop=make_cinema('bus-src-000.png','street')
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
def render(f):
 t=f/24;q=T.preceding(f);id=q['id'];act=T.action(f);aid=act['action'] if act else ''
 if t<T.a('D039'):
  # Preserved actual bus rear-side photograph, stationary curb/road. The actual
  # vertical door is visible on right side; open a perspective-matched slit on
  # its existing frame and let the queue approach it along sidewalk depth.
  frame=stop.start();d=ImageDraw.Draw(frame);op=e(t,.05,.8);doorpoly=[(1032,347),(1051,354),(1050,470),(1032,478)]
  openpoly=[(doorpoly[0][0],doorpoly[0][1]),(round(mix(1032,1051,op)),round(mix(347,354,op))),(round(mix(1032,1050,op)),round(mix(478,470,op))),(1032,478)]
  if op>.02:d.polygon(openpoly,fill=(29,39,39));d.line((1034,474,round(mix(1034,1048,op)),470),fill=(180,163,125),width=2)
  # Queue members move to the actual door before Amin; perspective scale and
  # fixed foot landing coordinates are solved separately for each stature.
  for n,start,end,aa,bb in [('souad',(1122,588,164),(1041,477,112),0,2.05),('hassan',(1155,607,177),(1043,477,116),.34,2.98),('amin',(1180,645,225),(1045,477,132),.55,4.18)]:
   if t>bb:continue
   xx,gg,hh,ft=finite_depth_walk(anchor,n,start,end,t,aa,bb,True,.80);p=pose(T,n,f,'tracking',gaze=(-.72,-.02),head=-2,feet=ft);actor(frame,stop,n,xx,gg,hh,p,True)
  # Bus body occludes a passenger crossing into the side door; don't alpha-fade
  # or reverse the bus. Preserve original body pixels on the occlusion mask.
  if t>1.30:
   m=Image.new('L',(W,H));md=ImageDraw.Draw(m);md.polygon([(812,308),(965,299),(1084,344),(1090,476),(980,505),(820,505)],fill=255);md.polygon(openpoly,fill=0);lay=stopbase.copy();lay.putalpha(m.filter(ImageFilter.GaussianBlur(.45)));frame.alpha_composite(lay)
  return camera(frame,1035 if t>1.45 else 895,435 if t>1.45 else 370,2.05 if t>1.45 else 1.10),{'shot':'actual stationary bus-side door, queue approaches and boards','cue':id,'door_open':op}
 if aid=='arrival-at-work':
  a=act['start_f']/24;b=act['end_f']/24;frame=door.start();x,ft=walk('amin',640,800,573,340,t,a,b,False,.8);actor(frame,door,'amin',x,573,340,pose(T,'amin',f,'tracking',gaze=(.65,.03),feet=ft));
  if f-act['start_f']<16:return reminder(frame,'08:48'),{'shot':'work arrival time','cue':id}
  return camera(frame,665,347,1.0),{'shot':'arrives at open warehouse','cue':id}
 frame=bus.start();u=e(t,T.a('D039'),T.b('D044'));dx=round(40-175*u);lay=Image.new('RGBA',(W,H));lay.alpha_composite(glass,(82-135+dx,12));lay.putalpha(mask);frame.alpha_composite(lay)
 # The same passenger is seated with his parcel throughout the call.
 x=1112;g=658;h=427;rail=(1031,450);tilt=1.3*math.sin(t*1.4);call=t<T.b('D043')+.2;helping=aid=='help-passenger-and-reminder';gp=(x+72,g-251)
 a=487/24;v=e(t,a+.41,a+2.41);hold=e(t,a+.03,a+.6)*(1-e(t,a+2.38,a+3.21))
 xx=903+49*hold-9*v;yy=478-11*hold-6*math.sin(math.pi*v)
 contact=(xx+43,yy)
 passenger=pose(T,'hassan',f,'tracking' if v<.86 else 'happy',gaze=(.65,.37),head=5*hold,lean=3*hold,squat=.1,grips={'right':(xx-45,yy+4)},wrist={'right':0},kinds={'right':'grip'})
 rr=actor(frame,bus,'hassan',842,566,303,passenger)
 propbox(frame,xx,yy);rr['restamp'](frame,'right')
 if helping:
  reach=e(t,a+.28,a+.79)*(1-e(t,a+2.35,a+3.09))
  hand=(mix(1031,contact[0],reach),mix(450,contact[1],reach))
  pp=pose(T,'amin',f,'tracking',gaze=(.7,.45),head=-4*reach,lean=-4*reach,grips={'right':hand,'left':(1181,525)},wrist={'right':75},kinds={'right':'grip'})
  ar=actor(frame,bus,'amin',x,g,h,pp,True)
  if t>a+3.5:return reminder(frame,'دوز عند سي الطاهر'),{'shot':'writes private reminder','cue':id}
  return camera(frame,976,397,1.36),{'shot':'helps seated passenger clear doorway','cue':id,'shared':reach>.99,'residual':math.dist(ar['grips']['right'],hand),'other':math.dist(rr['grips']['right'],(xx-45,yy+4))}
 ap=pose(T,'amin',f,'tracking' if id not in ('D043','D044') else 'sheepish',gaze=(.58,.03) if id!='D044' else (-.32,.59),head=tilt,lean=tilt,shift=.006*math.sin(t*1.4),grips={'right':rail,'left':gp} if call else {'right':rail},wrist={'right':90,'left':0},kinds={'right':'grip','left':'grip'} if call else {'right':'grip'})
 ar=actor(frame,bus,'amin',x,g,h,ap,True)
 if call:phone(frame,(ar['grips']['left'][0]+1,ar['grips']['left'][1]-13),47,tilt=-7);ar['restamp'](frame,'left')
 if id in ('D040','D042'):x0,y,z=(788,359,1.18)
 elif id=='D044':x0,y,z=(1091,360,1.92)
 else:x0,y,z=(1024,385,1.54)
 return camera(frame,x0,y,z),{'shot':'phone call on bus' if call else 'private curiosity','cue':id,'rail_error':math.dist(ar['grips']['right'],rail)}
