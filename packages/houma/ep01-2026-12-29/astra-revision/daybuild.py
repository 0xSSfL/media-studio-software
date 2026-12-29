from pathlib import Path
import shutil
base=Path('../day-qa/source').resolve()
dest=Path('day/source');dest.mkdir(exist_ok=True,parents=True)
for p in base.glob('*.py'):
 if p.name in ['day_common.py','s02.py','s03.py']:continue
 shutil.copy(p,dest/p.name)
for root,src in [(dest/'houma-excellence',base/'houma-excellence'),(Path('day/art'),Path('../day-scenes/art')),(Path('day/output'),Path('../day-scenes/output'))]:
 if not root.exists():root.symlink_to(src.resolve())
s=(base/'day_common.py').read_text()
s=s.replace("def actor(frame",'''@functools.lru_cache(32)
def pack_tile(h):
 p=photo(ROOT/'carry.png')
 return p.resize((round(.186*h),round(.24*h)),Image.Resampling.LANCZOS)
def actor(frame''')
s=s.replace("if bb:cin.actor",'''if n=='amin':
  d=1 if flip else -1
  sx,sy=r['shoulders']['left']; layer=Image.new('RGBA',im.size)
  z=pack_tile(round(h));px=sx+d*.037*h;py=sy-h*.035
  layer.alpha_composite(z,(round(px-z.width*.5),round(py)));layer.alpha_composite(im);im=layer
  # One visible shoulder strap follows the shoulder and the waist.
  v=ImageDraw.Draw(im)
  points=[(sx+d*h*.04,sy),(sx-d*h*.038,sy-.012*h),(sx-d*h*.066,sy+.079*h),(sx-d*h*.051,sy+.128*h),(sx+d*h*.016,sy+.148*h)]
  v.line(points,fill=(28,44,43),width=max(2,round(h*.02)),joint='curve')
  v.line(points,fill=(98,117,100),width=max(1,round(h*.006)),joint='curve');bb=im.getbbox()
 if bb:cin.actor''')
s=s.replace("anchor);im=Image.new", """anchor)
 # Finite depth: project pelvis down only as far as required for the
 # planted and swinging ankles. Leave the foot coordinates untouched.
 if getattr(p.feet,'active',False) and p.feet.start[1]!=p.feet.end[1]:
  v=P.R.attach(n); sc=h/P.R.ground_local(n);sg=-1 if flip else 1
  for side in ('left','right'):
   mid=np.array(v['knee_'+side]);hp=np.array(v['hip_'+side]);ank=np.array(v['ankle_'+side])
   limit=(np.linalg.norm(hp-mid)+np.linalg.norm(mid-ank))*sc*.998
   tx,ty=p.feet[side]
   hx=x+sg*sc*(hp[0]-P.R.MAN['characters'][n]['front']['neck'][0])+p.shift*h
   hy=g+sc*(hp[1]-P.R.ground_local(n))
   p.squat=max(p.squat,(ty-hy-math.sqrt(max(0,limit**2-(tx-hx)**2))+.45)/h)
  p.hip_roll=0.
 im=Image.new""")
(dest/'day_common.py').write_text(s)
s=(base/'s02.py').read_text()
a=s.index(' if t<T.b(\'D024\')+3.7:L.walk');b=s.index(' g=650;',a)
s=s[:a]+''' # No modulo resets in view. The customers pass once, then leave on a cut.
 if t<13.31:L.walk(frame,cin,C,'souad',t,387,10,394,116,cycle=.91,tint=(126,91,124))
 if t<11.8:L.walk(frame,cin,C,'hamza',t,457,-10,301,66,cycle=.81,tint=(105,117,142))
 if 15.66<t<24.6:L.walk(frame,cin,C,'souad',t-15.66,476,-21,418,134,cycle=.92,tint=(104,99,144))
 if 25.27<t<36.85:L.chat(frame,cin,C,'souad',t-25.27,258,575,213,flip=True,phase=.6)
 if 28.7<t<45.5:L.walk(frame,cin,C,'hamza',t-28.7,360,9,363,97,cycle=.87,tint=(145,101,82))
 if 51.8<t<65:L.walk(frame,cin,C,'souad',t-51.8,496,-13,402,129,cycle=.96,tint=(110,130,145))
 if 70.3<t:L.walk(frame,cin,C,'hamza',t-70.3,363,9,360,90,cycle=.98,tint=(93,117,134))
''' + s[b:]
s=s.replace('from day_common import *','from day_common import *\nfrom action_library import finite_depth_walk')
s=s.replace(" terr=t>=", " terr=t>=")
s=s.replace("tx,tf=walk('taher',1115,866,g,th,t,start,stop,True,.82)","tx,g,h,tf=finite_depth_walk(anchor,'taher',(779,593,422),(866,650,455),t,start,stop,True,.87)")
s=s.replace("T.q('D031',t)+T.q('D033',t)","T.q('D031',t)+T.q('D033',t)")
s=s.replace(" ap=pose(T,'amin',f,aex,",""" beat=pulse(t,T.a(id)-.16,T.a(id)+.35,T.b(id)+.39) if speaker=='amin' else 0.
  check=pulse(t,T.a('D031')+.2,T.a('D031')+1.16,T.b('D031'))
  hear=pulse(t,T.a('D032')+1.9,T.a('D032')+2.51,T.a('D032')+3.2)
  if id in ('D028','D030','D032','D034'):aex='tracking' if hear<.6 else 'suspicious'
  if id in ('D026','D027','D029','D033'):aex='neutral'
  ap=pose(T,'amin',f,aex,""")
s=s.replace("head=3*raisehand,lean=2*raisehand,hands={'right':(ax+66+28*raisehand,g-142-54*raisehand)}","head=3*beat+8*check+4*hear,lean=4*beat+4*check-3*hear,shift=.009*beat,squat=.007*beat,hands={'right':(ax+75+58*raisehand,g-139-68*raisehand)}")
s=s.replace("  tp=pose", """  # Release wrist settles while Taher considers asking for a favour.
  pause=pulse(t,T.a('D032')+.53,T.a('D032')+1.36,T.a('D032')+2.51)
  if id in ('D028','D030','D034'):tex='tracking'
  if id=='D032':tex='sheepish' if pause>.35 else 'tracking'
  tp=pose""").replace("head=4*te,lean=-2*te","head=-3*te+6*pause,lean=-2*te+1.5*pause").replace("tx-67-30*te,g-150-45*te","tx-.158*h-56*te,g-.33*h-63*te+23*pause")
s=s.replace(" elif id=='D031'",""" elif id in ('D025','D027','D029','D033') or id=='D032' and t>T.a(id)+3.05:x,y,z,l=(715,392,1.47,'shared gesture')
 elif id=='D031'""")
s=s.replace("900,329,2.20","949,344,2.19").replace("565,329,2.10","476,343,2.12")
s=s.replace("walk('amin',308,427","walk('amin',348,427").replace("244,575","244,575").replace("258,575,213","297,570,235").replace("t<36.85","t<32.6")
s=s.replace("if t<13.31:L.walk","if t<13.31:L.walk").replace("387,10,394","372,9,394")
s=s.replace("gaze=(-.68,.53","gaze=(.68,.53")
s=s.replace("grip=(966,371)","grip=(981,371)").replace("if aid in ('establish','customer-then-bike',","if aid=='customer-then-bike' and t<T.b('D024')+1.47:x,y,z,l=(432,386,2.21,'checks time before turning')\n elif aid in ('establish','customer-then-bike',")
s=s.replace("(715,392,1.47","(745,391,1.58").replace("elif id=='D032' and t>T.a(id)+3.05:x,y,z,l=(700,360,1.42,'evening invitation shared')","elif id=='D034' and t>T.b(id)-1.25:x,y,z,l=(736,362,1.56,'hears Hassan')")
(dest/'s02.py').write_text(s)
s=(base/'s03.py').read_text()
a=s.index(' # Background riders');b=s.index(" ap=pose(T,'amin'",a)
s=s[:a]+""" # The same passenger is seated with his parcel throughout the call.
 x=1112;g=658;h=427;rail=(1031,450);tilt=1.3*math.sin(t*1.4);call=t<T.b('D043')+.2;helping=aid=='help-passenger-and-reminder';gp=(x+65,g-252)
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
"""+s[b:]
s=s.replace("x0,y,z=(1046,337,1.78)","x0,y,z=(1024,385,1.54)").replace("x0,y,z=(1085,340,2.1)","x0,y,z=(1091,360,1.92)").replace("922+88*v","922+88*v")
s=s.replace("gaze=(-.58,.03)","gaze=(.58,.03)").replace("gp=(x+65,g-252)","gp=(x+72,g-251)")
(dest/'s03.py').write_text(s)
