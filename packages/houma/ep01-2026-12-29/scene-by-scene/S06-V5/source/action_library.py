"""Houma tested action refinements on exact original layered actors.
The finite walk adapts Ilyas EP001 world-foot stance/smooth swing method:
fixed support targets, finite alternating step-to cycles, no crossing frontal
feet, acceleration/deceleration, free-arm counter-swing. Not a new engine.
"""
from dataclasses import dataclass
import math

def smooth(x):x=max(0.,min(1.,x));return x*x*(3-2*x)
def steady_progress(u,ramp=.14):
 # Ease into/out of walk velocity without bunching half the steps in the
 # middle, as cubic smoothstep does. Constant central cadence.
 u=max(0.,min(1.,u));den=1-ramp
 if u<ramp:return u*u/(2*ramp*den)
 if u>1-ramp:return 1-(1-u)**2/(2*ramp*den)
 return (u-ramp/2)/den
class FeetTrack(dict):
 pass
TRACE=[]
def finite_walk(anchor,n,x0,x1,g,h,t,a,b,flip=False,cycle=.95,steady=False):
 # Finite authored footsteps. Screen-side lead remains ahead of rear foot
 # while actor art remains frontal. Never swap art labels on mirrored poses.
 d=x1-x0;sign=1 if d>=0 else -1;u=max(0,min(1,(t-a)/max(.001,b-a)));prog=steady_progress(u) if steady else smooth(u);x=x0+d*prog
 initial={k:anchor(n,x0,g,h,k,flip) for k in ('left','right')};lead=max(initial,key=lambda k:sign*initial[k][0]);trail=next(k for k in initial if k!=lead)
 # Keep each step below anatomically reachable front-view width. The Ilyas
 # reference's world-space stance is retained, but start/end and orientation
 # are explicit: no abrupt snap into perpetual cyclic locomotion.
 pairs=max(1,math.ceil(abs(d)/max(12,h*.16)),round((b-a)/max(.85,cycle*1.28)));step=d/pairs;phase=prog*2*pairs;idx=min(pairs-1,int(phase//2));sub=phase-2*idx
 if u>=1:idx=pairs-1;sub=2.
 front=smooth(sub);back=smooth(sub-1);ft=FeetTrack()
 for side,q in ((lead,front),(trail,back)):
  aa=initial[side];lift=h*.043*math.sin(math.pi*q) if 0<q<1 else 0.;ft[side]=(aa[0]+step*(idx+q),aa[1]-lift)
 moving=0<u<1;sw=math.sin(math.pi*sub) if moving else 0.;ft.support=trail if sub<1 else lead;ft.swing=sw;ft.active=moving;ft.direction=sign;ft.squat=.024+.010*abs(sw) if moving else 0.;ft.lean=sign*(2.0+1.0*abs(sw))*math.sin(math.pi*u) if moving else 0.;ft.flip=flip;ft.start=(x0,g);ft.end=(x1,g)
 return x,ft

def gait_pose(p,feet,n,x,g,h,flip,anchor):
 if not isinstance(feet,FeetTrack):return p
 # Maintain all authored grips. Only free arms counter-swing; preserve speech
 # gestures and prop ownership. Foot order is derived from actual actor flip.
 if feet.flip!=flip:raise ValueError(('gait orientation mismatch',n,feet.flip,flip))
 if not feet.active:return p
 p.squat+=feet.squat;p.lean+=feet.lean;p.shift+=.004*feet.direction*feet.swing
 for k in ('left','right'):
  if k not in p.grips and k not in p.hands:
   side=-1 if k=='left' else 1
   if flip:side=-side
   opposed=feet.swing*(1 if k==feet.support else -.8)
   p.hands[k]=(x+side*h*.145+feet.direction*h*.044*opposed,g-h*.292-h*.035*opposed)
   p.kinds[k]='fist'
 # Independent outward knee hints keep a frontal stance from folding across
 # its other leg. Correct orientation labels for mirrored actors.
 for k in ('left','right'):
  if k not in p.knees:
   side=(-1 if k=='left' else 1)*(-1 if flip else 1);p.knees[k]=(side*.72,.28)
 return p

def gait_receipt(n,p,r):
 if not isinstance(p.feet,FeetTrack):return
 f=p.feet;target=f;actual=r['ankles'];lead=max(target,key=lambda k:target[k][0]);trail=next(k for k in target if k!=lead);cross=actual[lead][0]<actual[trail][0]
 TRACE.append({'actor':n,'support':f.support,'active':f.active,'targets':{k:list(target[k]) for k in target},'actual':{k:list(actual[k]) for k in actual},'target_error':max(math.dist(target[k],actual[k]) for k in target),'screen_crossed':bool(cross)})

def lerp_point(a,b,u):u=smooth(u);return(a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u)
def ownership(t,a,b,source,dest):
 """Single rigid prop path; ownership only changes once target meets receiver."""
 u=smooth((t-a)/max(.001,b-a));return lerp_point(source,dest,u),u

def palm_target(ref,offset=(0,0)):return(ref[0]+offset[0],ref[1]+offset[1])

def finite_depth_walk(anchor,n,start,end,t,a,b,flip=False,cycle=.82,stride=.11,steady=False):
 """World-plane projected footsteps: each stance landing stays fixed in the
 screen projection even as body scale changes toward the camera/door."""
 u=max(0,min(1,(t-a)/max(.001,b-a)));pr=steady_progress(u) if steady else smooth(u);d=end[0]-start[0];sign=1 if d>=0 else -1
 def world(q):return tuple(x+(y-x)*q for x,y in zip(start,end))
 x,g,h=world(pr);aa={k:anchor(n,*start,k,flip) for k in ('left','right')};lead=max(aa,key=lambda k:sign*aa[k][0]);trail=next(k for k in aa if k!=lead)
 N=max(1,math.ceil(math.hypot(end[0]-start[0],end[1]-start[1])/max(16,(start[2]+end[2])*stride)),round((b-a)/max(.88,cycle*1.28)));phase=pr*2*N;idx=min(N-1,int(phase//2));sub=phase-idx*2
 if u>=1:idx=N-1;sub=2
 ft=FeetTrack()
 for k,q in ((lead,smooth(sub)),(trail,smooth(sub-1))):
  p0=anchor(n,*world(idx/N),k,flip);p1=anchor(n,*world((idx+1)/N),k,flip);ft[k]=(p0[0]+(p1[0]-p0[0])*q,p0[1]+(p1[1]-p0[1])*q-h*.043*math.sin(math.pi*q))
 ft.support=trail if sub<1 else lead;ft.swing=math.sin(math.pi*sub) if 0<u<1 else 0.;ft.active=0<u<1;ft.direction=sign;ft.squat=.027 if ft.active else 0;ft.lean=sign*2*math.sin(math.pi*u) if ft.active else 0;ft.flip=flip;ft.start=start;ft.end=end
 return x,g,h,ft
