"""Targeted original-cartoon background performance layer; no lead or engine changes.
Walks use a world-space planted stance and eased swing with alternating knees.
The reused cast artwork is rendered at background scale; optional clothing tint
creates distinct extras without changing core character identity.
"""
import math
import numpy as np
from PIL import Image,ImageDraw
from performance import Pose
from stage_hd import factor,scaled_pose,logical_receipt,xy

def s(x):x=max(0,min(1,x));return x*x*(3-2*x)
def cue(t,a,b):return s((t-a)/(b-a))
def render_extra(frame,cinema,C,n,x,g,h,p,flip=False,tint=None):
    scale=factor(frame);im=Image.new('RGBA',frame.size);native=C.P.draw_actor(im,n,x*scale,g*scale,h*scale,scaled_pose(p,scale),flip);r=logical_receipt(native,scale);bb=im.getbbox()
    if bb:
        im=im.crop(bb)
        if tint:
            # Restrict tint to original garment/cap pigments; preserve skin,
            # ink, art contours and facial expressions. No new main identity.
            a=np.asarray(im).copy();R,G,B=[a[:,:,k].astype(float) for k in range(3)];
            m=((G>R*1.13)&(G>B*.90)&(G>45)&(a[:,:,3]>20))|((R>G*1.45)&(R>B*1.4)&(G<100)&(a[:,:,3]>20))
            lum=.27*R+.58*G+.15*B
            for k,col in enumerate(tint):a[:,:,k]=np.where(m,np.clip(lum/105*col,0,255),a[:,:,k]).astype('uint8')
            im=Image.fromarray(a)
        cinema.actor(frame,im,(bb[0],bb[1]),feet=[xy((v[0],v[1]+h*.018),scale) for v in r['ankles'].values()],shadow=.68,wrap=.30)
    return r

def walk(frame,cinema,C,n,t,x0,v,g,h,*,cycle=.92,phase=0,tint=None,look=0,flip=None):
    d=1 if v>=0 else -1;flip=(v<0) if flip is None else flip;x=x0+v*t
    feet={};stride=v*cycle
    for side,offset in [('left',0),('right',.5)]:
        q=t/cycle+phase+offset;k=math.floor(q);f=q-k
        # body is continuous, stance anchor stays fixed in world until lift.
        a=C.anchor(n,0,g,h,side,flip);base=x0+v*((k-phase-offset)*cycle)+stride*.28+a[0]
        swing=s((f-.57)/.43);feet[side]=(base+stride*swing,a[1]-h*.052*math.sin(math.pi*swing))
    swing=math.sin(2*math.pi*(t/cycle+phase));hip=.012*math.sin(math.pi*2*(t/cycle+phase)+.3)
    hands={'left':(x-d*h*.11-v*.16*swing,g-h*.28+h*.035*swing),'right':(x+d*h*.11+v*.16*swing,g-h*.28-h*.035*swing)}
    p=Pose(expr='side',gaze=(.95*d,.02),head=.9*swing+look,lean=2*d+.7*swing,shift=hip,squat=.008*abs(swing),hands=hands,feet=feet,kinds={'left':'fist','right':'fist'},blink=max(0,1-abs(((t+.4)%3.7)-.10)/.11))
    return render_extra(frame,cinema,C,n,x,g,h,p,flip,tint)

def chat(frame,cinema,C,n,t,x,g,h,*,flip=False,tint=None,phase=0):
    # Listening, small nod, hand gesture once, then arm returns. No dialogue
    # added; secondary actors only provide life behind the story.
    a=cue(t,phase+.3,phase+.8)*(1-cue(t,phase+1.55,phase+2.1));d=-1 if flip else 1
    p=Pose(expr='tracking' if a<.3 else 'happy',gaze=(.65*d,.04),head=3*a,lean=2*d*a,shift=.006*a,hands={'right':(x+d*.13*h,g-.27*h-.13*h*a)},kinds={'right':'open'},blink=max(0,1-abs(((t-phase)%3.1)-.14)/.11))
    return render_extra(frame,cinema,C,n,x,g,h,p,flip,tint)
