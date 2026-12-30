"""Long-form Houma scenes 7–11. Reuses archived Light Tea cast, IK, CinemaFrame and ride geometry.
Original historical sources are preserved separately. Current cue timing is approved V3 only.
"""
import os,sys,json,math,time,subprocess,wave
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageFont
import numpy as np
from scipy.io import wavfile
import cartoon_scene as C
from performance import Pose
from character_look import set_light
from cinema2 import CinemaFrame
from props2 import draw_prop,anchors
import living_extras as L
W,H=1280,720; FPS=24; ROOT=Path(__file__).resolve().parent
e=C.ease; lerp=C.lerp; smooth=C.s
set_light(C.P,'amber')
timeline=json.load(open(ROOT/'timeline.json'))
def img(name):return Image.open(ROOT/name).convert('RGBA')
street=img('NEIGHBORHOOD-V54-LIVING-PLATE.png').resize((W,H),Image.Resampling.LANCZOS)
school=img('SCHOOL-CARTOON-CLEAN.png').resize((W,H),Image.Resampling.LANCZOS)
alley=img('ALLEY.png');alley=alley.resize((round(alley.width*H/alley.height),H),Image.Resampling.LANCZOS)
steel=img('BICYCLE-STEEL.png')
streetC=CinemaFrame(street,preset='cafe',light=(.7,-1),grain=.3)
schoolC=CinemaFrame(school,preset='street',light=(.65,-1),grain=.3)
alleyC=CinemaFrame(alley.crop((0,0,W,H)),preset='cafe',light=(.7,-1),grain=.25)
teaC=CinemaFrame(alley.crop((750,0,2030,H)),preset='cafe',light=(.7,-1),lamps=[(.5,.3,.13,.18)],grain=.25)
def actor(frame,cin,n,x,g,h,p,flip=False,shadow=True):
    if x<-h or x>W+h:return None
    im=Image.new('RGBA',(W,H));r=C.P.draw_actor(im,n,x,g,h,p,flip);bb=im.getbbox()
    if bb:cin.actor(frame,im.crop(bb),(bb[0],bb[1]),feet=[(v[0],v[1]+h*.016) for v in r['ankles'].values()] if shadow else [],shadow=1. if shadow else 0,wrap=.43)
    return r
def crop(frame,cx,cy,z):
    ww=W/(2*z);hh=H/(2*z);cx=max(ww,min(W-ww,cx));cy=max(hh,min(H-hh,cy))
    return frame.crop((round(cx-ww),round(cy-hh),round(cx+ww),round(cy+hh))).resize((W,H),Image.Resampling.BICUBIC).convert('RGB')
def planted_progress(n,x0,x1,x,g,h,flip=False):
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
        off=C.anchor(n,0,g,h,side,flip);pos=0.;lift=0.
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
def walk(n,x0,x1,g,h,t,a,b,flip=False):
    if t<=a:return x0,{}
    if t>=b:return x1,{}
    x=lerp(x0,x1,e(t,a,b))
    return x,planted_progress(n,x0,x1,x,g,h,flip)[0]
def walk_pose(p,n,x0,x1,x,g,h,flip=False):
    ft,gait=planted_progress(n,x0,x1,x,g,h,flip)
    p.feet=ft;d=-1 if flip else 1
    p.shift=.008*gait;p.squat=.009*abs(gait);p.head=1.7*gait;p.lean=d*(2.4+1.1*gait)
    for side,sign in [('left',-1),('right',1)]:
        if side not in p.grips:
            p.hands[side]=(x+d*sign*(h*.12+h*.055*gait),g-h*.29-sign*h*.027*gait)
            p.kinds[side]='fist'
    return p
def walking(n,x,g,h,t,velocity,flip=False):
    # Legacy compatibility only; primary stages call explicit planted_progress.
    return planted_progress(n,x,x,x,g,h,flip)[0]
def active(sc,t):
    rows=timeline[str(sc)]['cues']; q=next((q for q in rows if q['start']<=t<q['end']),None)
    prev=next((r for r in reversed(rows) if r['start']<=t),rows[0])
    return q,prev
def cue(sc,num):
    return next(r for r in timeline[str(sc)]['cues'] if int(r['id'][1:])==num)
def S(sc,num):return cue(sc,num)['start']
def E(sc,num):return cue(sc,num)['end']
def event(t,a,b,attack=.45,release=.5):return e(t,a,a+attack)*(1-e(t,b-release,b))
def bl(t,offset=0):
    v=(t+offset)%4.7
    return max(0,1-abs(v-.7)/.11)
rms={}
for sc in range(7,12):
    sr,d=wavfile.read(ROOT/'output'/f'scene-{sc:02}-dialogue.wav')
    q=d[:,0].astype(np.float32)/32768
    r=np.sqrt(np.mean(q.reshape(-1,2000)**2,axis=1));rms[sc]=r/max(.008,np.percentile(r[r>.002],90))
roles={'أمين':'amin','سي حسن':'hassan','سي الطاهر':'taher','أمين صغير':'amin','سي الطاهر الشاب':'taher'}
def mouth(sc,t,n):
    q,_=active(sc,t)
    if not q or roles[q['speaker']]!=n:return 0.
    v=rms[sc][min(len(rms[sc])-1,int(t*24))]
    return min(1,max(0,(v-.035)*.92))*min(1,(t-q['start']+.02)/.07,(q['end']-t)/.08)
def speaker(sc,t):
    q,p=active(sc,t);return roles[(q or p)['speaker']],int((q or p)['id'][1:]),q
def gesture(sc,t,n,strength=1):
    q,p=active(sc,t);g=0.
    if q and roles[q['speaker']]==n:
      u=(t-q['start'])/(q['end']-q['start']); g=math.sin(math.pi*min(1,max(0,u)))**1.25*strength
    return g
def talk_pose(sc,t,n,x,g,h,face=1,expr='neutral',gaze=None,amp=1.,rest=False,feet=None):
    q,p=active(sc,t);u=gesture(sc,t,n,amp)
    # Different gestures chosen by actual cue; avoid identical rhythmic arm loops.
    i=int(p['id'][1:]);d=face; style=i%4
    hand=(x+d*(h*(.13+.07*u)),g-h*(.29+(.08 if style!=2 else .03)*u))
    if style==1:hand=(x+d*h*(.13+.12*u),g-h*(.27+.12*u))
    if style==3:hand=(x+d*h*(.11-.025*u),g-h*(.29+.15*u))
    return Pose(expr=expr,gaze=gaze or (.67*d,.02),head=(2.6*u if style%2 else -3*u),lean=d*(1.7+2.8*u),shift=.009*d*u,squat=.003+.006*u,mouth=mouth(sc,t,n),blink=bl(t,{'amin':0,'taher':1.3,'hassan':2.4}[n]),hands={'right':hand},kinds={'right':'open' if u>.2 else 'fist'},feet=feet or {},elbows={'right':(.65*d,.8)})
def shot_dialogue(frame,sc,t,positions,wide=(640,360,1.05),overrides=None):
    n,i,q=speaker(sc,t); overrides=overrides or {}
    if i in overrides:return crop(frame,*overrides[i])
    # Open with two-shot, switch to motivated listener for last fraction of long replies.
    if q is None:return crop(frame,*wide)
    u=(t-q['start'])/(q['end']-q['start'])
    if n not in positions:return crop(frame,*wide)
    x,h=positions[n];cy=H-h*.65-45
    if q['end']-q['start']>5 and u>.77:
        other=next((x for x in positions if x!=n),n);x,h=positions[other];cy=H-h*.65-45
    if i%4==1:return crop(frame,*wide)
    return crop(frame,x,cy+25,1.42 if i%3==0 else 1.62)
# World-registered historical bicycle geometry and rig. True wheel angle = displacement / wheel radius.
C0=np.array([312.,454.]);CF=np.array([338.,440.]);R=62.
def bike_layer(scale,dist,theta):
    lay=Image.new('RGBA',(700,550));d=ImageDraw.Draw(lay)
    v=np.array([R*math.cos(theta),R*.89*math.sin(theta)]);pn=C0+v;pf=CF-v
    for x,y,rx,ry in [(160,430,98,102),(540,430,99,102)]:
        ang=dist/(113*scale)
        for k in range(28):
            z=k*2*math.pi/28+ang
            d.line((x,y,x+rx*math.cos(z),y+ry*math.sin(z)),fill=(143,124,103,220) if k%3==0 else (90,79,71,190),width=1)
    d.line(tuple(CF)+tuple(pf),fill=(119,108,93,255),width=7)
    d.rounded_rectangle((pf[0]-16,pf[1]-2,pf[0]+16,pf[1]+7),radius=2,fill=(55,48,45,255))
    lay.alpha_composite(steel);d=ImageDraw.Draw(lay)
    d.line(tuple(C0)+tuple(pn),fill=(71,62,55,255),width=10)
    d.line(tuple(C0+[0,-2])+tuple(pn+[0,-2]),fill=(180,164,138,255),width=5)
    d.ellipse((C0[0]-8,C0[1]-8,C0[0]+8,C0[1]+8),fill=(101,90,75,255))
    d.rounded_rectangle((pn[0]-18,pn[1]-2,pn[0]+18,pn[1]+6),radius=2,fill=(52,45,41,255))
    return lay.resize((round(700*scale),round(550*scale)),Image.Resampling.BILINEAR),pn,pf
def bike_on(frame,x,ground,scale,dist,theta,kickstand=False):
    y=ground-546*scale;lay,pn,pf=bike_layer(scale,dist,theta)
    pt=lambda a:(x+a[0]*scale,y+a[1]*scale)
    sd=ImageDraw.Draw(frame)
    for cx in (160,540):
        xx=x+cx*scale;sd.ellipse((xx-17,ground-3,xx+17,ground+4),fill=(55,37,41,115))
    frame.alpha_composite(lay,(round(x),round(y)))
    if kickstand:sd.line((x+305*scale,y+460*scale,x+282*scale,ground-2),fill=(60,45,40,255),width=max(2,round(scale*6)))
    return {'rack':pt((86,298)),'seat':pt((245,274)),'grip':pt((429,207)),'near':pt(pn),'far':pt(pf),'ground':ground}
def extra(frame,cin,n,t,x0,v,g,h,tint=None):
    x=x0+v*t
    if -h<x<W+h:L.walk(frame,cin,C,n,t,x0,v,g,h,tint=tint)
def street7(t):
    frame=streetC.start()
    # A pair of distant walkers crosses independent of the foreground conversation.
    if t<14:extra(frame,streetC,'souad',t,435,8,450,125,(103,110,124))
    if 9<t<23:extra(frame,streetC,'amin',t-9,660,-10,445,110,(110,81,53))
    n,i,q=speaker(7,t); x,feet=walk('amin',760,490,645,465,t,0,2,True)
    if t>E(7,90):x,feet=walk('amin',490,950,645,465,t,E(7,90),S(7,91),False)
    hp=talk_pose(7,t,'hassan',198,605,370,1,'happy' if i in (86,88) else 'neutral')
    actor(frame,streetC,'hassan',198,605,370,hp)
    leaving=t>E(7,90);ap=talk_pose(7,t,'amin',x,645,465,1 if leaving else -1,'sheepish' if i==87 else 'tracking',feet=feet)
    if t<2:ap=walk_pose(ap,'amin',760,490,x,645,465,True)
    if leaving:ap=walk_pose(ap,'amin',490,950,x,645,465,False)
    actor(frame,streetC,'amin',x,645,465,ap,not leaving)
    return shot_dialogue(frame,7,t,{'hassan':(198,370),'amin':(x,465)},wide=(540,360,1.05))
def static_alley(sc,t):
    # One coherent physical stage for invitation continuation and confession.
    frame=alleyC.start();G=650;scale=.65;bx=420
    b=bike_on(frame,bx,G,scale,0,math.radians(303),False)
    n,i,q=speaker(sc,t); A=390;T=895 if sc==9 else 742;AH=475;TH=520
    if sc==7 and t<S(7,91)+1:
      A,af=walk('amin',190,390,G,AH,t,E(7,90)+1.1,S(7,91)+1.0,False)
    else:af=None
    if sc==7:
      grip=e(t,S(7,94)-.3,E(7,94)+.6); test=event(t,E(7,94),S(7,95),.8,.6)
      exprA='tracking' if i<94 else 'wince' if i==95 else 'tracking'
      exprT='happy' if i==92 else 'sheepish' if i>=94 else 'neutral'
    else:
      grip=1.;test=0.;exprA='tracking' if i<109 else 'wince' if i==109 else 'sheepish' if i<117 else 'happy'
      exprT='sheepish' if i<=116 else 'happy' if i>=119 else 'tracking'
    ap=talk_pose(sc,t,'amin',A,G,AH,1,exprA,feet=af)
    if sc==7 and E(7,90)+1.1<t<S(7,91)+1:ap=walk_pose(ap,'amin',190,390,A,G,AH,False)
    # Support rack, fixed palm target during hesitation and reveal.
    if grip>.02:
      target=(lerp(A+70,b['rack'][0],grip),lerp(G-140,b['rack'][1],grip))
      ap.grips={'right':target};ap.hands={};ap.kinds={'right':'grip'};ap.wrist={'right':-90}
    tp=talk_pose(sc,t,'taher',T,G,TH,-1,exprT,gaze=(-.65,.35 if sc==9 and i in (108,112,116) else .04))
    tp.grips={'left':b['grip']} if sc==7 else {};tp.wrist={'left':0};tp.kinds['left']='grip' if sc==7 else 'fist'
    if sc==9:
       confession=event(t,S(9,108)-.6,E(9,108)+1,.7,.8)
       memory=event(t,S(9,112)-.25,E(9,112)+.6,.7,.9)
       granddaughter=event(t,S(9,114)-.25,E(9,114)+.8,.6,.8)
       shame=event(t,S(9,116)-.25,E(9,116)+.65,.65,.8)
       resolve=event(t,S(9,117)-.2,E(9,119)+.8,.6,.9)
       # Keep contact while the old man looks down, shares memory, then turns toward Amin.
       tp.expr='tracking' if max(confession,shame)>.08 else 'tracking' if max(memory,granddaughter)>.08 else tp.expr
       tp.gaze=(-.62, .04+.55*max(confession,shame)-.25*granddaughter)
       tp.head+=7*confession+5*shame-4*granddaughter
       tp.lean-=3.7*max(confession,shame);tp.squat+=.014*max(confession,shame)
       tp.hands['right']=(T-TH*(.12+.06*memory+.10*granddaughter),G-TH*(.29+.07*memory+.15*granddaughter))
       tp.kinds['right']='open' if max(memory,granddaughter)>.25 else 'fist'
       ap.expr='tracking' if max(confession,memory,shame)>.08 else 'sheepish' if resolve>.08 else ap.expr
       ap.gaze=(.72,.04+.38*confession+.14*memory)
       ap.head+=-7*confession+5*resolve;ap.lean+=3.3*resolve;ap.squat+=.01*memory
       ap.hands['left']=(A+AH*(.09+.16*resolve),G-AH*(.28+.15*resolve))
       ap.kinds['left']='open' if resolve>.25 else 'fist'
    if test:
       p=C.anchor('taher',T,G,TH,'right',True);tp.feet={'right':(lerp(p[0],b['near'][0],test*.68),lerp(p[1],b['near'][1]-12,test*.68))}
       tp.lean=-3*test;tp.squat=.03*test
    ar=actor(frame,alleyC,'amin',A,G,AH,ap)
    tr=actor(frame,alleyC,'taher',T,G,TH,tp,True)
    if grip>.99:ar['restamp'](frame,'right')
    if sc==7:tr['restamp'](frame,'left')
    if sc==7 and t>E(7,96)+.8:return crop(frame,b['rack'][0]+45,b['seat'][1]+65,2.25)
    if sc==7 and E(7,94)<t<S(7,95):return crop(frame,b['seat'][0]+25,390,1.15)
    if sc==9 and t>=88.9:return crop(frame,b['seat'][0]+30,520,1.68)
    if sc==9 and E(9,119)<t<S(9,120):return crop(frame,b['grip'][0]-85,b['grip'][1]+115,1.25)
    if sc==9:
      if i in (108,112,114,116,119) and q is not None:
        return crop(frame,T if n=='taher' else A,345,1.28)
      return crop(frame,640,360,1.02)
    return shot_dialogue(frame,sc,t,{'taher':(T,TH),'amin':(A,AH)},wide=(610,375,1.05))
def cycle_stage(sc,t,base,dist,scale,rider,coach,RH,CH,ground,mount,support,theta,camera,stop=0.,hassan=None):
    if sc==8:
      frame=schoolC.start();cin=schoolC
    else:
      frame=alley.crop((round(camera),0,round(camera)+W,H)).copy();cin=alleyC
    x=base+dist-camera
    b=bike_on(frame,x,ground,scale,dist,theta,False)
    # Coach walks in the same coordinate system as bicycle until release; no independent sliding.
    cx=x-44 if support else base-camera-44
    if isinstance(support,tuple):cx=support[0]-camera;support=support[1]
    rp=b['seat'][0]+10; standx=b['seat'][0]+28
    align=0.
    if sc==10:
      # Move hips toward saddle without changing the validated solo ride.
      align=1-e(t,75.0,78.0)
      rp-=10*align
    rg=b['seat'][1]+RH*(.271 if rider=='amin' else .297)+8
    riderx=lerp(standx,rp,mount);riderg=lerp(ground,rg-8*align,mount)+(.064 if sc==8 else .035)*RH*stop*mount
    near=b['near'];far=b['far']
    p1=C.anchor(rider,standx,ground,RH,'left',False);p2=C.anchor(rider,standx,ground,RH,'right',False)
    nf=(lerp(p1[0],near[0]-4,mount),lerp(p1[1],near[1]-10,mount))
    ff=(lerp(p2[0],far[0]-3,mount),lerp(p2[1],far[1]-10,mount))
    if sc==10 and t<2.58:
      farstep=e(t,.62,1.56);nearstep=e(t,1.15,2.20)
      nf=(lerp(p1[0],near[0]-4,nearstep),lerp(p1[1],near[1]-10,nearstep)-29*math.sin(math.pi*nearstep))
      ff=(lerp(p2[0],far[0]-3,farstep),lerp(p2[1],far[1]-10,farstep)-15*math.sin(math.pi*farstep))
    if stop>0 and mount>.2:nf=(lerp(nf[0],b['seat'][0]-15,stop),lerp(nf[1],ground-10,stop))
    if mount<.3 and ((sc==10 and t>E(10,146)+1.) or (sc==8 and t>E(8,106)+.8)):
      d0=444 if sc==8 else (350+2*math.pi*113*scale*.72*3);d1=d0+(55 if sc==8 else 65)
      start=base+d0-camera+b['seat'][0]-x+28;end=start+d1-d0
      fs,_=planted_progress(rider,start,end,riderx,ground,RH,False);nf=fs.get('left',nf);ff=fs.get('right',ff)
    n,i,q=speaker(sc,t); active_ride=mount>.75 and stop<.99
    coach_pose=talk_pose(sc,t,coach,cx,ground,CH,1,'tracking' if support else 'happy')
    if support:
        coach_pose.grips={'right':b['rack']};coach_pose.hands={};coach_pose.wrist={'right':-90};coach_pose.kinds={'right':'grip'}
        coach_pose.lean=3
        if sc==8:coach_pose.squat=.09;coach_pose.lean=8
        if sc==10 and i==132:
            coach_pose.hands={'left':(cx+CH*.11,ground-CH*.38)};coach_pose.kinds['left']='open';coach_pose.gaze=(-.7,.03);coach_pose.expr='neutral'
        bounds=[0,48,124] if sc==8 else [0,110,205,290,350]
        lo,hi=next(((a,b) for a,b in zip(bounds,bounds[1:]) if dist<=b+.001),(bounds[-2],bounds[-1]))
        if lo<=dist<=hi:
            ft,gait=planted_progress(coach,base+lo-camera-44,base+hi-camera-44,cx,ground,CH,False)
            coach_pose.feet=ft;coach_pose.shift=.005*gait;coach_pose.squat+=(.005*abs(gait));coach_pose.head=1.4*gait
            coach_pose.hands['left']=(cx-CH*.12,ground-CH*.28+CH*.04*gait);coach_pose.kinds['left']='fist'
        if sc==10 and i==132:
            coach_pose.hands['left']=(cx+CH*.11,ground-CH*.38);coach_pose.kinds['left']='open'
    elif sc==10 and S(10,140)<t<S(10,144):
        target=base+dist-67-camera;start=base+350-44-camera
        coach_pose=walk_pose(coach_pose,coach,start,target,cx,ground,CH,False)
    elif sc==10 and t>E(10,146):
        end0=base+350+2*math.pi*113*scale*.72*3-67-camera
        coach_pose=walk_pose(coach_pose,coach,end0,end0+65,cx,ground,CH,False)
    cr=actor(frame,cin,coach,cx,ground,CH,coach_pose)
    expr='sheepish' if (sc==8 and i<103) or (sc==10 and i in (123,125,127,135,138)) else 'happy' if (sc==8 and i>=103) or (sc==10 and i in (143,144,146)) else 'tracking'
    if sc==8:
      if active_ride:expr='tracking'
      elif i>=103:expr='happy'
    rider_pose=Pose(expr=expr,gaze=(.88,.38 if (sc==10 and i<128 and active_ride) else .04),head=(-5 if sc==8 and active_ride else -4)+2*math.sin(theta)*mount,lean=6+2.5*math.sin(theta)*mount,shift=.003*math.cos(theta),squat=.006,mouth=mouth(sc,t,rider),blink=bl(t,1.1),grips={'right':b['grip']},wrist={'right':0},kinds={'right':'grip','left':'fist'},hands={'left':(riderx-35,riderg-RH*.25)},feet={'left':nf,'right':ff},knees={'left':(.8,.15),'right':(.7,.2)},elbows={'right':(.6,.8),'left':(-.4,.9)})
    if sc==10 and mount>.95 and (340/24<t<430/24 or 1195/24<t<1260/24):
      # Saddle center alone is not enough: constrain the tiny pelvis accommodation
      # to the actual near-leg reach during the lower pedal arc. This keeps shoe
      # planted while allowing a few pixels of seated weight shift.
      at=C.P.R.attach(rider);gl=C.P.R.ground_local(rider);neck=C.P.R.MAN['characters'][rider]['front']['neck'];ss=RH/gl
      ref=lambda z:np.array([riderx+(z[0]-neck[0])*ss,riderg+(z[1]-gl)*ss])
      a0=ref(at['hip_left']);a1=ref(at['hip_right']);bc=(a0+a1)*.5
      angle=math.radians(rider_pose.lean);v=a0-bc
      hip=bc+np.array([rider_pose.shift*RH,rider_pose.squat*RH])+np.array([v[0]*math.cos(angle)-v[1]*math.sin(angle),v[0]*math.sin(angle)+v[1]*math.cos(angle)])
      leg=(math.dist(at['hip_left'],at['knee_left'])+math.dist(at['knee_left'],at['ankle_left']))*ss
      delta=np.array(nf)-hip;dlen=np.linalg.norm(delta);over=max(0,dlen-leg+1.)
      if over:
        edge=event(t,340/24,430/24,.3,.3)+event(t,1195/24,1260/24,.3,.3)
        fix=delta/dlen*over*edge;rider_pose.shift+=fix[0]/RH;rider_pose.squat+=fix[1]/RH
    rr=actor(frame,cin,rider,riderx,riderg,RH,rider_pose,False,not active_ride)
    if cr and support:cr['restamp'](frame,'right')
    if rr:rr['restamp'](frame,'right')
    if hassan is not None:
        hx,hflip=hassan
        hp=talk_pose(sc,t,'hassan',hx,ground,420,1 if not hflip else -1,'happy')
        if t<S(10,129)+.5:hp=walk_pose(hp,'hassan',-130,130,hx,ground,420,False)
        elif t>E(10,132):hp=walk_pose(hp,'hassan',130,-230,hx,ground,420,True)
        actor(frame,cin,'hassan',hx,ground,420,hp,hflip)
    return frame,{'rider':(riderx,RH),'coach':(cx,CH),'b':b,'cr':cr,'rr':rr,'travel':dist,'theta':theta,'support':bool(support),'near_target':nf,'far_target':ff}
def childhood(t):
    sc=8;scale=.41;G=642;base=185;RH=365;CH=500
    # Small child, bright school plate, full old cartoon character identity.
    step1=48*e(t,E(8,98)+.2,S(8,99)-.3)
    step2=76*e(t,E(8,100),S(8,101))
    solo=320*e(t,E(8,102)+.45,S(8,103)-.45)
    dist=step1+step2+solo;m=1.;stop=0.
    if S(8,99)-.6<t<E(8,100):stop=1.
    if t>E(8,100):stop=1-e(t,E(8,100),S(8,101))
    if t>E(8,102):stop=e(t,S(8,103)-.8,S(8,103))
    release=E(8,102)+.5
    support=(base+step1+step2-44,False) if t>=release else True
    if t>E(8,106):
      m=1-e(t,E(8,106),E(8,106)+.8);dist+=55*e(t,E(8,106)+.8,55)
    theta=math.radians(303)+dist/(113*scale)
    frame,dat=cycle_stage(8,t,base,dist,scale,'amin','taher',RH,CH,G,m,support,theta,0,stop)
    # Memory is explicit through daylight, half-size child, background school bags/children.
    if t<11:extra(frame,schoolC,'amin',t,920,-8,450,110,(107,90,54))
    if 10<t<24:extra(frame,schoolC,'hassan',t-10,800,7,430,110,(99,113,122))
    if t<2:return crop(frame,dat['b']['rack'][0]+30,dat['b']['seat'][1],1.9),dat
    if E(8,98)<t<S(8,99) or E(8,100)<t<S(8,101) or E(8,102)<t<S(8,103):return crop(frame,640,360,1.0),dat
    return shot_dialogue(frame,8,t,{'amin':dat['rider'],'taher':dat['coach']},wide=(640,360,1.0)),dat
def lesson(t):
    sc=10;scale=.65;G=650;base=270;RH=520;CH=475
    m=e(t,.72,2.36);stop=0.;dist=0.;camera=0.;hassan=None;support=True
    # Attempt one: short assisted push and actual grounded brake.
    if t<S(10,129):
      dist=110*e(t,E(10,124),S(10,125)-.5)
      stop=e(t,S(10,125)-.6,S(10,125)+.35)
    # Witness arrives, on stopped first attempt. D132 is a protective brake demonstration.
    elif t<S(10,133):
      dist=110;stop=1.
      hx,feet=walk('hassan',-130,130,G,420,t,S(10,129)-1,S(10,129)+.5,False)
      if t>E(10,132):hx=lerp(hx,-230,e(t,E(10,132),S(10,133)))
      hassan=(hx,t>E(10,132))
      if t>E(10,132)+.5:
        d2=95*e(t,E(10,132)+.5,S(10,133)-.7);dist+=d2;stop=1-e(t,E(10,132)+.35,E(10,132)+.9)+e(t,S(10,133)-.7,S(10,133)-.25)
    # Attempt two has already reached 205px, then actual second stop and encouragement.
    elif t<S(10,137):
      dist=205;stop=1.-e(t,E(10,136),S(10,137))
      dist+=85*e(t,E(10,136),S(10,137))
    # Third assisted push, release, three complete crank rotations, unbroken wide tracking.
    else:
      assisted=290+60*e(t,S(10,137),E(10,139))
      release=E(10,139)+.35;ride_end=S(10,140)-.7
      full=2*math.pi*113*scale*.72*3
      solo=full*e(t,release,ride_end)
      dist=assisted+solo
      if t>=release:
        # Coach stops at release, then approaches after rider brakes.
        coach_world=base+350-44
        if t>=S(10,140):coach_world=lerp(coach_world,base+dist-67,e(t,S(10,140),S(10,144)))
        support=(coach_world,False)
      stop=e(t,ride_end-.5,ride_end+.5)
      if t>E(10,146):
        u=e(t,E(10,146),120);dist+=65*u;m=1-e(t,E(10,146),E(10,146)+1.1);support=(base+dist-67,False)
    # Preserve full wheelbase during all action. Wide camera starts tracking after release;
    # coach remains in view for early independent travel and falls naturally behind.
    camera=min(alley.width-W,max(0,base+dist-400))
    theta=math.radians(303)+dist/(113*scale*.72)
    if S(10,141)<=t<E(10,141) or S(10,143)<=t<E(10,143):
      # Answer from the coach's actual world position rather than empty wall.
      coach_world=support[0] if isinstance(support,tuple) else base+dist-44
      camera=min(alley.width-W,max(0,coach_world-530))
    frame,dat=cycle_stage(10,t,base,dist,scale,'taher','amin',RH,CH,G,m,support,theta,camera,stop,hassan)
    if t<2.58:return crop(frame,470,360,1.02),dat
    if E(10,139)<t<S(10,140):return frame.convert('RGB'),dat
    if S(10,140)<=t<E(10,140):return crop(frame,dat['rider'][0],310,1.6),dat
    if S(10,141)<=t<E(10,141) or S(10,143)<=t<E(10,143):return crop(frame,dat['coach'][0],325,1.65),dat
    if t>E(10,143):
      out=crop(frame,(dat['rider'][0]+dat['coach'][0])*.5,370,1.04)
      if t>119.55:out=Image.blend(out,Image.new('RGB',(W,H),(26,19,18)),e(t,119.55,119.98))
      return out,dat
    if (E(10,124)<t<S(10,125)) or (E(10,132)<t<S(10,133)) or (E(10,136)<t<S(10,137)):return frame.convert('RGB'),dat
    if S(10,129)<=t<E(10,132)+.15:
      if int(speaker(10,t)[1])==132:return crop(frame,dat['b']['grip'][0]-65,385,1.2),dat
      return crop(frame,550,350,1.05),dat
    return shot_dialogue(frame,10,t,{'taher':dat['rider'],'amin':dat['coach']},wide=(640,360,1.0)),dat
def seat(frame,x,y):
    d=ImageDraw.Draw(frame);ink=(62,40,33);wood=(121,78,43);hi=(170,114,63)
    for a,b in [(x-54,x-44),(x+54,x+44)]:d.line((a,y,b,y+105),fill=ink,width=13);d.line((a+2,y+2,b+2,y+100),fill=wood,width=6)
    d.rounded_rectangle((x-69,y-9,x+69,y+15),radius=7,fill=wood,outline=ink,width=3);d.line((x-60,y-5,x+58,y-5),fill=hi,width=3)
def phone(frame,x,y,show=None):
    d=ImageDraw.Draw(frame);d.rounded_rectangle((x-37,y-15,x+37,y+15),radius=6,fill=(27,33,31),outline=(18,17,17),width=2)
    d.rounded_rectangle((x-32,y-10,x+32,y+10),radius=3,fill=(46,63,56))
    if show:d.text((x,y),show,fill=(236,230,211),anchor='mm',font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',12))
def tea_pot(frame,cx,cy,angle):
    # Original scene-specific Moroccan metal teapot, not a new cast asset.
    # Compact silver body with curved beak, lid, polished handle and engraved bands.
    im=Image.new('RGBA',(150,115));d=ImageDraw.Draw(im)
    ink=(76,62,51,255);silver=(169,166,151,255);light=(227,221,196,255)
    d.arc((89,28,145,88),270,90,fill=ink,width=8);d.arc((91,30,141,87),270,90,fill=light,width=3)
    d.polygon([(46,61),(21,43),(9,24),(17,20),(31,36),(58,48)],fill=silver,outline=ink)
    d.line((13,23,26,41,50,56),fill=light,width=4)
    d.ellipse((39,39,109,94),fill=silver,outline=ink,width=3)
    d.ellipse((49,45,70,87),fill=(208,202,179,255));d.arc((43,54,105,88),0,180,fill=(104,99,84,255),width=3)
    d.ellipse((49,33,100,47),fill=light,outline=ink,width=2);d.ellipse((71,24,80,35),fill=ink)
    d.ellipse((52,92,98,99),fill=(111,105,91,255),outline=ink,width=2)
    for xx in range(54,98,8):d.arc((xx,66,xx+6,75),0,180,fill=(109,93,72,255),width=1)
    im=im.resize((100,77),Image.Resampling.LANCZOS).rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
    frame.alpha_composite(im,(round(cx-im.width/2),round(cy-im.height/2)))
    a=math.radians(-angle);c0,s0=math.cos(a),math.sin(a)
    def p(x,y):
      x=(x-75)*2/3;y=(y-57.5)*2/3;return (cx+x*c0-y*s0,cy+x*s0+y*c0)
    return p(15,24),p(131,54)
def tea(t):
    frame=teaC.start();AX,TX=420,850;G=650;AH,TH=500,520
    bike_on(frame,935,648,.42,0,math.radians(303),True)
    if t<22:extra(frame,teaC,'souad',t,-130,65,536,200,(100,76,52))
    seat(frame,AX+5,550);seat(frame,TX-5,550)
    table=(640,654);tw=320;top=anchors('table',table,tw)['surface'][1];ga=(567,top+9);gt=(711,top+9);gw=55
    n,i,q=speaker(11,t); alarm=event(t,E(11,161),S(11,162),.7,.5)
    pour=event(t,.4,3.3,.45,.65);cx=lerp(778,738,pour);cy=lerp(top-30,top-79,pour);angle=27*pour
    # Contact handle is derived from the same transform used to draw pot.
    a=math.radians(-angle);hx=cx+(131-75)*2/3*math.cos(a)-(54-57.5)*2/3*math.sin(a);hy=cy+(131-75)*2/3*math.sin(a)+(54-57.5)*2/3*math.cos(a)
    tp=talk_pose(11,t,'taher',TX,G,TH,-1,'happy' if i in (147,151,154,159,161,163) else 'neutral')
    tp.squat=.103;tp.feet={'left':(TX+44,G-10),'right':(TX-51,G-10)};tp.grips={'right':anchors('glass',gt,gw,fill=.60)['grip']};tp.wrist={'right':-5};tp.kinds={'right':'grip','left':'open'};tp.hands={'left':(TX-45,G-150-gesture(11,t,'taher')*45)}
    if t<3.65:tp.grips={'right':(hx,hy)};tp.wrist['right']=angle
    else:
      # Tea glass remains ON tabletop after pot is put down, free hand relaxes.
      tp.grips={};tp.kinds['right']='open';tp.hands['right']=(TX-68,G-145)
    tr=actor(frame,teaC,'taher',TX,G,TH,tp,True)
    ae='wince' if i in (159,160,161,162) else 'happy' if i in (148,150,153,163) else 'tracking'
    ap=talk_pose(11,t,'amin',AX,G,AH,1,ae,gaze=(.65,.5 if alarm else .04));ap.squat=.103;ap.feet={'left':(AX-44,G-10),'right':(AX+51,G-10)}
    sip=event(t,E(11,155)+.3,S(11,156)-.1,.45,.48)
    cupx=lerp(ga[0],AX+35,sip);cupy=lerp(ga[1],G-190,sip)
    if sip>.001:
      ap.grips={'right':anchors('glass',(cupx,cupy),gw,fill=.53)['grip']};ap.hands={};ap.kinds={'right':'grip'};ap.wrist={'right':-5}
    # Reach to left edge of the original phone, establish grip before lift.
    phone_start=E(11,161);phone_end=S(11,162)
    reach=e(t,phone_start,phone_start+.65);lift=e(t,phone_start+.65,phone_start+1.2)*(1-e(t,phone_end-1.1,phone_end-.45))
    hold=reach*(1-e(t,phone_end-.45,phone_end));px=lerp(603,542,lift);py=lerp(top+17,top-35,lift)
    if hold>.001:
      ap.expr='tracking';ap.gaze=(.58,.57);ap.lean=7*hold;ap.shift=.028*hold;ap.grips={'right':(lerp(AX+85,px,hold),lerp(G-145,py,hold))};ap.hands={};ap.kinds={'right':'grip'};ap.wrist={'right':-5-15*lift}
    ar=actor(frame,teaC,'amin',AX,G,AH,ap)
    draw_prop(frame,'table',table,tw);draw_prop(frame,'glass',(cupx,cupy),gw,fill=.53);draw_prop(frame,'glass',gt,gw,fill=lerp(.12,.60,e(t,.9,2.9)))
    tip,handle=tea_pot(frame,cx,cy,angle)
    if .9<t<2.9:
      rim=anchors('glass',gt,gw,fill=.45)['rim'];d=ImageDraw.Draw(frame);d.line((tip[0],tip[1],rim[0],rim[1]+6),fill=(165,97,39,230),width=3)
    # Warm steam is subtle, not a moving image cutout.
    d=ImageDraw.Draw(frame)
    for cx in ((gt[0],) if sip>.05 else (ga[0],gt[0])):
      for j in range(2):
       pts=[(cx+(j-0.5)*6+2*math.sin(t*1.6+k*.45+j),top-12-k*3.2) for k in range(8)]
       d.line(pts,fill=(230,211,179,90),width=2)
    display=None
    if E(11,161)<t<S(11,162):
      f=(t-E(11,161))/(S(11,162)-E(11,161));display='07:00' if f<.28 else '06:15' if f<.68 else '06:20'
    if hold>.99:
      # Bind actual rendered palm to phone edge, not a detached hand target.
      actual=ar['grips']['right'];phone(frame,actual[0]+37,round(actual[1]),display);ar['restamp_arm'](frame,'right')
    else:phone(frame,640,round(top+17),display)
    if t<3.65:tr['restamp_arm'](frame,'right')
    if sip>.001:ar['restamp_arm'](frame,'right')
    if S(11,152)-1.7<t<E(11,155)+2.:
      hx=lerp(-140,165,e(t,S(11,152)-1.7,S(11,152)+.2));hx=lerp(hx,-160,e(t,E(11,155),E(11,155)+2.))
      left=t>E(11,155);hp=talk_pose(11,t,'hassan',hx,G,408,-1 if left else 1,'happy')
      if t<S(11,152)+.2:hp=walk_pose(hp,'hassan',-140,165,hx,G,408,False)
      if left:hp=walk_pose(hp,'hassan',165,-160,hx,G,408,True)
      actor(frame,teaC,'hassan',hx,G,408,hp,left)
    if t<.4:
      # New location/time beat: establish the tea set before the pour detail.
      return Image.blend(Image.new('RGB',(W,H),(26,19,18)),crop(frame,640,360,1.0),e(t,0,.38))
    if t<3.4:return crop(frame,705,412,2.15)
    if E(11,155)+.3<t<S(11,156)-.1:return crop(frame,520,420,1.6)
    if E(11,161)<t<S(11,162):return crop(frame,570,top-24,1.85)
    if t>E(11,163):return frame.convert('RGB')
    return shot_dialogue(frame,11,t,{'amin':(AX,AH),'taher':(TX,TH),'hassan':(165,408)},wide=(640,360,1.0))
def render(sc,t):
    if sc==7:return (street7(t) if t<E(7,90)+.2 else static_alley(7,t)),{}
    if sc==8:return childhood(t)
    if sc==9:return static_alley(9,t),{}
    if sc==10:return lesson(t)
    if sc==11:return tea(t),{}
