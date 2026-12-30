"""Reusable Studio distance-planted gait and settle. Extracted verbatim from actual corrected Houma stage. Adapter supplies actor-specific anchor geometry."""
import math
def smooth(x):
 x=max(0,min(1,x));return x*x*(3-2*x)
def lerp(a,b,t):return a+(b-a)*t
def e(t,a,b):return smooth((t-a)/(b-a))
def planted_progress(anchor,n,x0,x1,x,g,h,flip=False):
    # EP001's planted-world support + eased swing. Distance-indexed (not fake time):
    # stationary pelvis => stationary soles. Each alternating foot has explicit
    # previous/new world contacts and arrives in a normal two-foot stance.
    travel=abs(x1-x0)
    if travel<.001:return {},0.
    direction=1 if x1>x0 else -1
    f=max(0,min(1,(x-x0)/(x1-x0)))
    steps=max(2,math.ceil(travel/(h*.135)))
    delta=travel/steps
    q=f*steps; feet={}
    for i,side in enumerate(('left','right')):
        off=anchor(n,0,g,h,side,flip);pos=0.;lift=0.
        for k in range(i,steps,2):
            # Swing alternates; final two steps share the final stance x1.
            target=travel if k>=steps-2 else min(travel,(k+1.25)*delta)
            u=smooth((q-k-.12)/.76)
            if u>0:
                pos=lerp(pos,target,u);lift=h*.045*math.sin(math.pi*u)
            if q<k+1:break
        feet[side]=(x0+direction*pos+off[0],off[1]-lift)
    gait=math.sin(math.pi*q)*min(1,q,steps-q)
    return feet,gait
def walk(anchor,n,x0,x1,g,h,t,a,b,flip=False):
    if t<=a:return x0,{}
    if t>=b:return x1,{}
    x=lerp(x0,x1,e(t,a,b))
    return x,planted_progress(anchor,n,x0,x1,x,g,h,flip)[0]
def walk_pose(anchor,p,n,x0,x1,x,g,h,flip=False):
    ft,gait=planted_progress(anchor,n,x0,x1,x,g,h,flip)
    p.feet=ft;d=-1 if flip else 1
    p.shift=.008*gait;p.squat=.009*abs(gait);p.head=1.7*gait;p.lean=d*(2.4+1.1*gait)
    for side,sign in [('left',-1),('right',1)]:
        if side not in p.grips:
            p.hands[side]=(x+d*sign*(h*.12+h*.055*gait),g-h*.29-sign*h*.027*gait)
            p.kinds[side]='fist'
    return p
def walking(anchor,n,x,g,h,t,velocity,flip=False):
    # Legacy compatibility only; primary stages call explicit planted_progress.
    return planted_progress(anchor,n,x,x,x,g,h,flip)[0]
