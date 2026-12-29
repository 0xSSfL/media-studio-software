"""Bounded planted support foot motion, derived from actual Ilyas EP001 walk.
Recovered source uses period .86s / stance .58. Here each alternating footstep
has a fixed planted world coordinate, explicit swing path and planted final
stance with endpoint deceleration. Supports projected ground/scale.
"""
import math
from functools import lru_cache
def ease(q):
 q=max(0,min(1,q));return q*q*(3-2*q)
def progress(q):
 # Trapezoid distance law, 18% acceleration/deceleration; constant middle.
 q=max(0,min(1,q));a=.18;k=1/(1-a)
 if q<a:return .5*k*q*q/a
 if q>1-a:return 1-.5*k*(1-q)*(1-q)/a
 return k*(q-a*.5)
def lerp(a,b,u):return a+(b-a)*u
def coord(path,q):
 u=progress(q);return tuple(lerp(a,b,u) for a,b in zip(path[0],path[1]))
def anchor(P,n,x,g,h,side,flip):
 at=P.R.attach(n);nx=P.R.MAN['characters'][n]['front']['neck'][0];gl=P.R.ground_local(n);k=at['ankle_'+side];s=h/gl
 return (x+(-1 if flip else 1)*(k[0]-nx)*s,g+(k[1]-gl)*s)
def track(P,n,t,start,end,path,flip=False):
 """path endpoints (root x, ground y, height), t in seconds. Returns world
 ankle targets, stance flags, root and coordinated body intent."""
 dur=end-start;q=max(0,min(1,(t-start)/dur));x,g,h=coord(path,q)
 # Ilyas period 0.86s: two steps per cycle. Bound lateral stride so source
 # designed limbs can reach. At 340px h, 38px/step is comfortable.
 length=math.dist(path[0][:2],path[1][:2]);steps=max(2,round(dur/(.86/2)),math.ceil(length/(max(path[0][2],path[1][2])*.12)))
 # even steps ensures both feet finish separately before final resting pose
 if steps%2:steps+=1
 # one alternating swing in each step, both feet otherwise planted.
 z=min(steps,q*steps);idx=min(steps-1,int(z));p=z-idx;phase=ease(p)
 # 8% double-support at each step edge; 84% active swing.
 swing=ease((p-.08)/.84)
 foot={};stances={}
 for j,side in enumerate(('left','right')):
  # Previous completed swing of this foot and next target. All coordinates
  # analytically anchored from a fixed world sample, never from moving root.
  prior=idx-1 if (idx-1)%2==j else idx-2
  if prior<0:old=anchor(P,n,*path[0],side,flip)
  else:
   qq=1 if prior>=steps-2 else min(1,(prior+1.25)/steps)
   old=anchor(P,n,*coord(path,qq),side,flip)
  if idx%2==j:
   qq=1 if idx>=steps-2 else min(1,(idx+1.25)/steps)
   new=anchor(P,n,*coord(path,qq),side,flip)
   foot[side]=(lerp(old[0],new[0],swing),lerp(old[1],new[1],swing)-h*.036*math.sin(math.pi*swing))
   stances[side]=not (.08<p<.92)
  else:
   foot[side]=old;stances[side]=True
 if q>=1:
  foot={s:anchor(P,n,*path[1],s,flip) for s in ('left','right')};stances={'left':True,'right':True}
 # lower pelvis during load, coordinated asymmetric weight shift.
 strength=min(1,q*8,(1-q)*8);sign=1 if path[1][0]>=path[0][0] else -1
 squat=.048+.019*strength*(1-abs(math.sin(math.pi*p)))
 shift=sign*strength*(1 if idx%2==0 else -1)*.009*math.sin(math.pi*p)
 lean=sign*3.5*strength;arm_phase=math.sin(2*math.pi*(z/2))*strength
 return {'x':x,'g':g,'h':h,'feet':foot,'stance':stances,'shift':shift,'squat':squat,'lean':lean,'arm_phase':arm_phase,'step':idx,'q':q,'period_s':dur*2/steps}
