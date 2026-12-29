"""Alley morning: missed bus, neighbor invitation, exact D019-D038."""
from day_common import *
from action_library import finite_depth_walk
from plate_repairs import street_cinema,street_vendor
T=Timeline(2);set_light(P,'terrace');cin=street_cinema();busfiles=sorted((ART/'bus-refined').glob('*.jpg'));assert len(busfiles)==57;buscin=make_cinema('bus-src-000.png')
def customer_actor(frame,cin,f):
 # The customer already emerges at the far alley after the bus cutaway.
 # Feet stay on the actual clear paving to the right of the teal leaf.
 if not 376<=f<783:return
 t=f/24;begin=(410,282,48);finish=(352,635,315)
 x,g,h,ft=finite_depth_walk(anchor,'souad',begin,finish,t,376/24,665/24,False,.91)
 look=pulse(f,665,701,748)
 p=pose(T,'souad',f,'tracking',gaze=(-.15,.18) if f<665 else (-.94,-.22),head=-1+4*look,lean=-1,feet=ft)
 if f>=665:p.hands={'left':(x-28,g-.37*h-35*look)};p.feet={k:anchor('souad',x,g,h,k,False) for k in ('left','right')}
 p.mouth=0
 if f<665:p=gait_pose(p,ft,'souad',x,g,h,False,anchor)
 L.render_extra(frame,cin,C,'souad',x,g,h,p,False,(146,76,99))

def phone_pocket(frame,r,f,hidden=False):
 # Same real shirt pocket in both halves of the original scene.
 x,y=r['grips']['right'];nx,ny=r['neck'];scale=factor(frame);seam=round(ny+40)
 tile=Image.new('RGBA',frame.size);phone(tile,(x,y-11),42)
 if hidden:tile.paste((0,0,0,0),rect((0,seam,W,H),scale))
 frame.alpha_composite(tile)
 r['restamp'](frame,'right')

def render(f):
 t=f/24;act=T.action(f);aid=act['action'] if act else '';q=T.preceding(f);id=q['id'];speaker=SP.get(q['speaker']);
 # Actual authorized source rear-bus geometry, previous art-preserving wheel fix.
 if aid=='bus-departing':
  k=min(56,f-act['start_f']);frame=photo(busfiles[k]).copy();return frame.convert('RGB'),{'shot':'bus alone recedes along existing road; no pursuit','bus_frame':k}
 frame=stage(cin);street_vendor(frame,cin); # Deep planted background walk and local customer activity.
 # No modulo resets in view. The customers pass once, then leave on a cut.
 # One distinct male errand passer; no cloned Souad background silhouette.
 if t<11.8:L.walk(frame,cin,C,'hamza',t,457,-10,301,66,cycle=.81,tint=(105,117,142))
 customer_actor(frame,cin,f)
 if 28.7<t<45.5:L.walk(frame,cin,C,'hamza',t-28.7,360,9,363,97,cycle=.87,tint=(145,101,82))
 if 51.8<t<65:L.walk(frame,cin,C,'souad',t-51.8,496,-13,402,129,cycle=.96,tint=(110,130,145))
 if 70.3<t:L.walk(frame,cin,C,'hamza',t-70.3,363,9,360,90,cycle=.98,tint=(93,117,134))
 g=650;ah=440;tx=866;th=455;hx=149;hg=597;hh=338
 # shopkeeper greets and points down street; later returns to genuine customer.
 hq=T.q('D021',t)+T.q('D037',t);hex='happy' if id in ('D019','D023','D037','D038') else 'tracking'
 hp=pose(T,'hassan',f,hex,gaze=(.70,.03),head=3*hq,lean=2*hq,hands={'right':(hx+60+49*hq,hg-112-48*hq)},kinds={'right':'open'});hr=actor(frame,cin,'hassan',hx,hg,hh,hp)
 # Actual Amin bag posture and two short, planted walking beats to bike and stop.
 if t<T.a('D019'):ax,af=walk('amin',348,427,g,ah,t,0,T.a('D019'))
 elif t<T.b('D024')+3.7:
  ax=427;af={}
  if aid=='customer-then-bike':ax,af=walk('amin',427,565,g,ah,t,T.b('D024')+.20,T.a('D025')-.10)
 elif t<T.a('D038'):ax=565;af={}
 else:ax,af=walk('amin',565,392,g,ah,t,T.a('D038')+.65,T.fs/24,False)
 raisehand=T.q('D020',t)+T.q('D025',t)+T.q('D027',t)+T.q('D029',t)+T.q('D031',t)+T.q('D033',t);aex='wince' if id in ('D022','D024') else 'sheepish' if id in ('D028','D030','D032','D034') else 'happy' if id in ('D025','D027','D035','D038') else 'tracking'
 if f>=576:
  # After complaining, lower/reach toward pocket before withdrawing the same
  # handset. It starts occluded by the pocket, then rises into viewing position.
  u=e(f,584,595);v=e(f,595,607)
  gx=mix(ax+76,ax+37,u);gy=mix(g-140, g-132,u)
  gx=mix(gx,ax+60,v);gy=mix(gy,g-210,v)
  ap=pose(T,'amin',f,'tracking' if f>=598 else aex,gaze=(.15,.72 if f>=592 else .05),head=5*v,grips={'right':(gx,gy)},wrist={'right':0},feet=af,kinds={'right':'grip' if f>=590 else 'open'})
  ar=actor(frame,cin,'amin',ax,g,ah,ap)
  if f>=590:phone_pocket(frame,ar,f,True)
 else:
  beat=pulse(t,T.a(id)-.16,T.a(id)+.35,T.b(id)+.39) if speaker=='amin' else 0.
  check=pulse(t,T.a('D031')+.2,T.a('D031')+1.16,T.b('D031'))
  hear=pulse(t,T.a('D032')+1.9,T.a('D032')+2.51,T.a('D032')+3.2)
  if id in ('D028','D030','D032','D034'):aex='tracking' if hear<.6 else 'suspicious'
  if id in ('D026','D027','D029','D033'):aex='neutral'
  ap=pose(T,'amin',f,aex,gaze=(-.6,.02) if t<T.b('D024') else (.72,.52 if id in ('D031','D034') else .02),head=3*beat+8*check+4*hear,lean=4*beat+4*check-3*hear,shift=.009*beat,squat=.007*beat,hands={'right':(ax+75+58*raisehand,g-139-68*raisehand)},kinds={'right':'open'},feet=af);ar=actor(frame,cin,'amin',ax,g,ah,ap)
 # Taher actually holds exact original red-bike handle, enters after missed bus.
 terr=t>=T.b('D024')+1.05
 if terr:
  h=th;grip=(981,371);te=T.q('D026',t)+T.q('D028',t)+T.q('D032',t)+T.q('D034',t)+T.q('D036',t);tex='sheepish' if id in ('D027','D028','D029','D030','D031','D032') else 'happy' if id in ('D025','D026','D036') else 'tracking'
  start=T.b('D024')+1.05;stop=T.a('D025')-.10;tx,g,h,tf=finite_depth_walk(anchor,'taher',(779,593,422),(866,650,455),t,start,stop,True,.87);u=e(t,stop-.65,stop);gp=(mix(tx+67,grip[0],u),mix(g-160,grip[1],u))
  # Release wrist settles while Taher considers asking for a favour.
  pause=pulse(t,T.a('D032')+.53,T.a('D032')+1.36,T.a('D032')+2.51)
  if id in ('D028','D030','D034'):tex='tracking'
  if id=='D032':tex='sheepish' if pause>.35 else 'tracking'
  tp=pose(T,'taher',f,tex,gaze=(.68,.53 if id in ('D028','D030') else .04),head=-3*te+6*pause,lean=-2*te+1.5*pause,grips={'left':gp} if u>.02 else {},wrist={'left':-90},hands={'right':(tx-.158*h-56*te,g-.33*h-63*te+23*pause)},kinds={'left':'grip' if u>.02 else 'fist','right':'open'},feet=tf);tr=actor(frame,cin,'taher',tx,g,h,tp,True)
 # wide establishing and action, medium over-shoulder/solo dialogue, true bike insert.
 if aid=='customer-then-bike' and t<T.b('D024')+1.47:x,y,z,l=(432,386,2.21,'checks time before turning')
 elif aid in ('establish','customer-then-bike','walk-for-bus','look-back') or id in ('D037','D038'):x,y,z,l=(640,359,1.02,'living lane')
 elif t<T.a('D025'):
  if speaker=='hassan':x,y,z,l=(220,350,1.46,'Hassan shop doorway')
  else:x,y,z,l=(427,328,2.04,'Amin missed bus reaction')
 elif id in ('D025','D027','D029','D033') or id=='D032' and t>T.a(id)+3.05:x,y,z,l=(745,391,1.58,'shared gesture')
 elif id=='D031' and T.a(id)+1.4<t<T.a(id)+2.7:x,y,z,l=(1024,466,2.25,'bicycle inspection insert')
 elif id=='D034' and t>T.b(id)-1.25:x,y,z,l=(736,362,1.56,'hears Hassan')
 elif id in ('D026','D028','D030','D032','D034','D036'):x,y,z,l=(949,344,2.19,'Taher speaks and hesitates')
 elif id=='D035':x,y,z,l=(700,356,1.40,'farewell')
 else:x,y,z,l=(476,343,2.12,'Amin curiosity')
 return camera(frame,x,y,z),{'shot':l,'cue':id,'bike_grip_error':math.dist(tr['grips']['left'],grip) if terr and u>=.999 else None}
