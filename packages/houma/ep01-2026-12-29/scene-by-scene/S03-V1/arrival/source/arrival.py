"""S03 actual warehouse entry, recovered approved plate/chair/stage, no phone overlay."""
from day_common import *
from action_library import FeetTrack
from workshop_seat import HX,HG,HH,CHAIR_X,CHAIR_G
T=Timeline(3);set_light(P,'cafe');door=make_cinema('work-source.png','cafe')
START=(652,456,258);END=(588,552,320)
@functools.lru_cache(2)
def seat_tile(scale):
 return photo(ROOT/'workshop-chair.png').resize((122*scale,134*scale),Image.Resampling.LANCZOS)
def draw_chair_hd(frame):
 s=factor(frame);p=seat_tile(s);sh=Image.new('RGBA',frame.size);ImageDraw.Draw(sh).ellipse(rect((CHAIR_X-52,CHAIR_G-12,CHAIR_X+54,CHAIR_G+9),s),fill=(55,35,22,92));frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5*s)));frame.alpha_composite(p,(round(CHAIR_X*s-p.width/2),round(CHAIR_G*s-p.height)))
def step(t,a,b):
 # exact established path, with three finite pairs and low toe clearance. No
 # flip during entry, no reverse walk, stop before greeting.
 u=clamp=(max(0,min(1,(t-a)/(b-a))));pr=s(u);x,g,h=tuple(mix(x,y,pr) for x,y in zip(START,END))
 def loc(q):return tuple(mix(x,y,q) for x,y in zip(START,END))
 initial={k:anchor('amin',*START,k,False) for k in ('left','right')};lead=min(initial,key=lambda k:initial[k][0]);trail=next(k for k in initial if k!=lead)
 N=3;phase=pr*2*N;idx=min(N-1,int(phase//2));sub=phase-2*idx
 if u>=1:idx=N-1;sub=2
 ft=FeetTrack()
 for k,q in ((lead,s(sub)),(trail,s(sub-1))):
  p0=anchor('amin',*loc(idx/N),k,False);p1=anchor('amin',*loc((idx+1)/N),k,False)
  ft[k]=(mix(p0[0],p1[0],q),mix(p0[1],p1[1],q)-h*.012*math.sin(math.pi*q))
 ft.support=trail if sub<1 else lead;ft.swing=math.sin(math.pi*sub) if 0<u<1 else 0;ft.active=0<u<1;ft.direction=-1;ft.squat=.016 if ft.active else 0;ft.lean=-1.3*math.sin(math.pi*u) if ft.active else 0;ft.flip=False;ft.start=START;ft.end=END
 return x,g,h,ft
def render(f):
 assert 656<=f<728
 t=f/24;frame=stage(door);draw_chair_hd(frame)
 # Hamza is in the room before Amin enters. He looks at the door then
 # tracks Amin, not a closed-eye talking grin before anyone greets.
 hp=pose(T,'hamza',f,'tracking',gaze=(.66,.02),head=2,lean=2,squat=.10,hands={'left':(HX-29,HG-55),'right':(HX+28,HG-55)},kinds={'left':'open','right':'open'},feet={'left':(HX-28,HG-8),'right':(HX+30,HG-8)},knees={'left':(-.9,.4),'right':(.9,.4)})
 hr=actor(frame,door,'hamza',HX,HG,HH,hp)
 xx,gg,hh,ft=step(t,656/24,716/24);turn=e(t,696/24,724/24);ap=pose(T,'amin',f,'tracking' if f<724 else 'happy',gaze=(-.30-.32*turn,.03),head=2*turn,feet=ft)
 ar=actor(frame,door,'amin',xx,gg,hh,ap,False)
 return camera(frame,665,347,1.0),{'f':f,'shot':'arrival from doorway, Hamza seated from first frame','amin_root':[xx,gg,hh],'amin_face':'tracking' if f<724 else 'happy','amin_ankles':ar['ankles'],'amin_targets':dict(ft),'amin_support':ft.support,'amin_active':ft.active,'hamza_hip':hr['hips'],'hamza_ankles':hr['ankles'],'hamza_face':'tracking','chair':[CHAIR_X,CHAIR_G],'bag_owner':'amin-shoulder','shoe':'approved tan day footwear'}
