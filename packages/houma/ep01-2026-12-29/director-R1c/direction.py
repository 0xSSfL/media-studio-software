"""EP01 R1. Source-space direction utilities for Pose, pixel targets and frame timing."""
from math import sin,cos,pi
def ease(t,a,b):
 v=min(1,max(0,(t-a)/(b-a)))
 return v*v*(3-2*v)
def hold(t,a,b,c,d):
 return ease(t,a,b)*(1-ease(t,c,d))
def glance(p,t,keys,target,nod=4):
 a,b,c,d=keys
 q=hold(t,a,b,c,d)
 h=hold(t,a+3,b+6,c+2,d+6)
 p.gaze=tuple(u+(v-u)*q for u,v in zip(p.gaze,target))
 p.head+=nod*h
 p.turn+=target[0]*h*.38
def brace(p,t,start,load,end,sign=1,depth=.031):
 # Planted ankle targets and hand-space sockets are preserved.
 u=hold(t,start,load,load+2,end)
 p.squat+=depth*u;p.lean+=sign*3.6*u;p.shift+=sign*.009*u
 p.head-=sign*1.8*u
def step(t,start,end,a,b,clearance):
 u=ease(t,start,end)
 return (a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*ease(t,start,start+.65*(end-start))-clearance*sin(pi*u))
