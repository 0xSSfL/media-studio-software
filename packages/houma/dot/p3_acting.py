# Imported 2026-12-25 from Free Delivery canonical snapshot (619-entry final-source.zip,
# sha256 459beed5...), path/config adaptations only; see docs/FREE-DELIVERY-INTEGRATION.md.
"""HOU­MA / Free Delivery. Two-carrier and seated performance built on the Light Tea cast.
All positions are camera-space px. +y is down; h is the cast's drawn standing height.
No change to the cast atlas, IK, lighting or native camera layout. Supports are
projected from ACTUAL walking treads before the carriers are staged. Ground may
be a height, callable, or StairGround; grips are transformed prop anchors.
"""
from __future__ import annotations
from dataclasses import dataclass, field, replace
from functools import lru_cache
from bisect import bisect_right
import math
from PIL import Image
import performance as P

def cl(x,a=0.,b=1.): return max(a,min(b,float(x)))
def mix(a,b,u): return a+(b-a)*u
def sm(x): x=cl(x);return x*x*(3.-2.*x)
def xy(v):return float(v[0]),float(v[1])
def add(a,b):return a[0]+b[0],a[1]+b[1]
def rot(v,angle):
    w=math.radians(angle);c,s=math.cos(w),math.sin(w);return c*v[0]-s*v[1],s*v[0]+c*v[1]
def eyeframe(t,offset=0.):
    q=(t+.47*offset)%4.17
    return max(0.,1.-abs(q-.115)/.095) if q<.24 else 0.
def _ground(g,x):
    return float(g.body_y(x) if hasattr(g,'body_y') else g(x) if callable(g) else g)
def _contact(g,x):
    return xy(g.contact(x)) if hasattr(g,'contact') else (x,_ground(g,x))
def _idx(v,i):return v[i] if isinstance(v,(tuple,list)) else v
def _anchor_pair(v):
    if isinstance(v,dict):
        for a,b in [('grip_left','grip_right'),('left','right'),('handle_left','handle_right'),('L','R')]:
            if a in v and b in v:return xy(v[a]),xy(v[b])
        raise KeyError('expected grip_left/grip_right from the projected prop')
    return xy(v[0]),xy(v[1])

class StairGround:
    """Projected tread-contact intervals; support planes are hard, pelvis motion is smooth."""
    def __init__(self,anchors,snap=True,supports=None):
        self.points=sorted(xy(q) for q in anchors);self.snap=snap
        if not self.points:raise ValueError('no actual tread anchors')
        self.xs=[q[0] for q in self.points]
        self.edges=[(a+b)*.5 for a,b in zip(self.xs,self.xs[1:])]
        self.supports=[] if supports is None else sorted(supports,key=lambda a:min(a[0][0],a[1][0]))
    @classmethod
    def from_camera(cls,meta,W,H,inset=.08):
        def px(q):return (q[0]*W,q[1]*H)
        anchors=[px(s['uv'] if isinstance(s,dict) else s) for s in meta.get('steps',[])]
        supports=[]
        for row in meta.get('supports',[]):
            pair=row.get('front_uv') if isinstance(row,dict) else row
            if not pair or len(pair)!=2:continue
            a,b=map(px,pair)
            if b[0]<a[0]:a,b=b,a
            if b[0]-a[0]<.001:continue
            f=min(float(inset),3./max(.01,b[0]-a[0]))
            supports.append(((mix(a[0],b[0],f),mix(a[1],b[1],f)),(mix(b[0],a[0],f),mix(b[1],a[1],f))))
        if not anchors: anchors=[((a[0]+b[0])*.5,(a[1]+b[1])*.5) for a,b in supports]
        return cls(anchors,supports=supports)
    def contact(self,x):
        if self.supports:
            a,b=min(self.supports,key=lambda p:max(p[0][0]-x,x-p[1][0],0.))
            q=cl(x,a[0],b[0]);return q,mix(a[1],b[1],cl((q-a[0])/max(.00001,b[0]-a[0])))
        i=bisect_right(self.edges,x);return x,self.points[i][1] if self.snap else self.body_y(x)
    def body_y(self,x):
        i=bisect_right(self.xs,x)
        if i<=0:return self.points[0][1]
        if i>=len(self.points):return self.points[-1][1]
        a,b=self.points[i-1],self.points[i]
        return mix(a[1],b[1],cl((x-a[0])/max(1.e-5,b[0]-a[0])))
    def __call__(self,x):return self.contact(x)[1]

@dataclass
class ActorBlock:
    name:str
    x:float
    ground:float
    h:float
    pose:P.Pose
    flip:bool=False
    hand:str|None=None
    target:tuple|None=None
    residual:float=0.
    foot_states:dict=field(default_factory=dict)
    feet_error:dict=field(default_factory=dict)
    seat:tuple|None=None
    @property
    def position(self):return self.x,self.ground,self.h
    def moved(self,dx,dy):
        tr=lambda q:(q[0]+dx,q[1]+dy)
        p=replace(self.pose,hands={k:tr(q) for k,q in self.pose.hands.items()},grips={k:tr(q) for k,q in self.pose.grips.items()},feet={k:tr(q) for k,q in self.pose.feet.items()})
        return replace(self,x=self.x+dx,ground=self.ground+dy,pose=p,target=tr(self.target) if self.target is not None else None,seat=tr(self.seat) if self.seat is not None else None)

@lru_cache(maxsize=8)
def anatomy(n,f):
    at=P.R.attach(n);gl=P.R.ground_local(n);nx=P.R.MAN['characters'][n]['front']['neck'][0];sgn=-1 if f else 1
    v={k:((p[0]-nx)*sgn/gl,(p[1]-gl)/gl) for k,p in at.items()}
    v['base']=tuple((x+y)/2 for x,y in zip(v['hip_left'],v['hip_right']))
    for s in ('left','right'):
        hand=P.R.PARTS[n,'hand-'+s+'-grip'];a,b=hand['pivot_px'],hand['grip_point_px']
        v['palm_'+s]=((b[0]-a[0])*sgn/gl,(b[1]-a[1])/gl)
        bp=P.R.part_img(n,'foot-'+s).getbbox();fi=P.R.PARTS[n,'foot-'+s]['pivot_px']
        v['sole_'+s]=(bp[3]-fi[1])/gl
        for kind,keys in [('arm',('shoulder','elbow','wrist')),('leg',('hip','knee','ankle'))]:
            a,b,c=(v[k+'_'+s] for k in keys)
            v[kind+'_'+s]=math.dist(a,b)+math.dist(b,c)
    return v
def body_joint(A,k,p,h):
    a=A[k];b=A['base'];theta=p.hip_roll if k.startswith('hip_') and p.hip_roll is not None else p.lean
    v=rot((a[0]-b[0],a[1]-b[1]),theta)
    return h*(b[0]+p.shift+v[0]),h*(b[1]+p.squat+v[1])

def foot_plan(n,f,x0,ground,h,travel=0.,direction=1,lag=0.,amount=1.,root=None):
    A=anatomy(n,f);root=x0-travel if root is None else root;d=1 if direction>=0 else -1
    cycle={'amin':.246,'hassan':.166,'souad':.178,'taher':.27}.get(n,.22)*h
    lat0={s:A['ankle_'+s][0]*h for s in ('left','right')}
    if isinstance(ground,StairGround):
        # A short-legged cast member cannot span two full risers. Constrain
        # width + half-stride to the *projected tread pitch*, not to a global
        # fixed pixel cap. Hips remain unchanged and the body solve stays honest.
        pitches=[b-a for a,b in zip(ground.xs,ground.xs[1:]) if b-a>1.]
        if pitches:
            natural=abs(lat0['left']-lat0['right'])+.5*cycle
            squeeze=min(1.,max(.36,(min(pitches)-6.)*.96/max(1e-6,natural)))
            center=(lat0['left']+lat0['right'])*.5
            lat0={s:center+(v-center)*squeeze for s,v in lat0.items()};cycle*=squeeze
    progress=d*travel/cycle;amount=cl(amount);feet={};state={};duty=.58
    for i,s in enumerate(('left','right')):
        lat=lat0[s];phase=i*.5+lag;w=progress+phase;k=math.floor(w);u=w-k
        cx=root+lat+d*(k+.5*duty-phase)*cycle;a=_contact(ground,cx);b=_contact(ground,cx+d*cycle)
        if u<=duty: fx,fy=a;st='plant';swing=0.
        else:
            v=(u-duty)/(1-duty);z=sm(v);fx=mix(a[0],b[0],z);fy=mix(a[1],b[1],z)
            if b[1]<a[1]:fy=mix(a[1],b[1],sm(min(1.,v*2.4)))
            if b[1]>a[1]:fy=mix(a[1],b[1],sm(max(0.,(v-.55)/.45)))
            swing=math.sin(math.pi*v)**1.15*(.026 if n=='hassan' else .051)*h
            fy-=swing;st='swing'
        stand=_contact(ground,x0+lat)
        # Lock each stance to its recorded tread. 'walk' scales expression and swing,
        # not the world-space position of a planted shoe (a sliding foot breaks the gag).
        if amount<.5:fx=mix(stand[0],fx,2*amount);fy=mix(stand[1],fy,2*amount)
        if st=='plant' and hasattr(ground,'contact'):fx,fy=_contact(ground,fx)
        feet[s]=(fx,fy-A['sole_'+s]*h)
        state[s]={'state':st if amount>.01 else 'plant','swing':swing*amount,'sole':(fx,fy),'phase':u,'cycle_index':k}
    return feet,state

def _constraints(A,p,h,goal=None,hand='right'):
    out=[]
    for s,g in p.feet.items():
        k='hip_'+s;j=body_joint(A,k,p,h);out.append((g[0]-j[0],g[1]-j[1],A['leg_'+s]*h*.998,s))
    if goal is not None:
        palm=rot(tuple(v*h for v in A['palm_'+hand]),p.wrist.get(hand,0.))
        j=body_joint(A,'shoulder_'+hand,p,h)
        out.append((goal[0]-palm[0]-j[0],goal[1]-palm[1]-j[1],A['arm_'+hand]*h*.998,hand+'_hand'))
    return out
def _fit(A,x0,Y,h,p,goal=None,hand='right'):
    """The five-DOF drawing is a translation of three reach discs at a fixed lean.
    Find the smallest shared displacement that respects registered hips/shoulder.
    The prop and planted feet never move to hide an unreachable target."""
    discs=_constraints(A,p,h,goal,hand)
    def solve(y):
        lo=-math.inf;hi=math.inf
        for cx,cy,r,k in discs:
            delta=r*r-(cy-y)*(cy-y)
            if delta<0:return None
            z=math.sqrt(delta);lo=max(lo,cx-z);hi=min(hi,cx+z)
        if lo>hi:return None
        x=cl(x0,lo,hi);return x,(x-x0)**2+(y-Y)**2*1.4
    i0=solve(Y)
    if i0 is not None:return i0[0],{q[3]:0. for q in discs}
    lo=max(cy-r for _,cy,r,_ in discs);hi=min(cy+r for _,cy,r,_ in discs)
    best=None
    if lo<=hi:
        seeds=[cl(Y,lo,hi),lo,hi]+[mix(lo,hi,i/24) for i in range(1,24)]
        for y in seeds:
            v=solve(y)
            if v is not None and (best is None or v[1]<best[0]):best=v[1],v[0],y
        if best is not None:
            step=(hi-lo)/24
            for _ in range(4):
                step*=.4
                for y in (best[2]-step,best[2]+step):
                    v=solve(y)
                    if v is not None and v[1]<best[0]:best=v[1],v[0],y
            p.squat+=(best[2]-Y)/h;return best[1],{q[3]:0. for q in discs}
    # Rare contradictory artistic blocking: alternate minimum radial projection.
    # Surface ALL achieved endpoint errors to the caller; never falsify a hand/sole.
    x,y=x0,Y
    for _ in range(16):
        for cx,cy,r,k in discs:
            dx=x-cx;dy=y-cy;d=math.hypot(dx,dy)
            if d>r:x=cx+dx*r/d;y=cy+dy*r/d
    p.squat+=(y-Y)/h
    return x,{k:max(0.,math.hypot(x-cx,y-cy)-r) for cx,cy,r,k in discs}

def _one(n,inward,goal,ground,h,t,travel,direction,lift,effort,setback,glance,foot_path,anchor_space,walk,i):
    goal=xy(goal);h=float(h);f=inward<0;hand='right';A=anatomy(n,f)
    x0=goal[0]-inward*h*(.304 if n=='amin' else .308);Y=_ground(ground,x0);lag=.0 if i==0 else .14
    dt=travel/max(1.,h)*2*math.pi/(.246 if n=='amin' else .166)+lag*2*math.pi
    eff=cl(effort);bad=cl(setback);u=cl(lift);gl=cl(glance);breath=(math.sin(t*(2. if i==0 else 1.63)+lag*9)+1)*.5
    sway=math.sin(dt)*cl(walk);close=math.sin(dt*2)*cl(walk)
    squat=(.020 if n=='amin' else .012)+.005*breath+.005*(1-close)+(.050 if n=='amin' else .025)*(1-u)+.026*bad
    lean=inward*(4.5+2.8*eff-.9*breath+7*bad)+1.2*direction*sway
    # An effort cue is not 20 seconds with both eyes squeezed shut. Each
    # carrier braces and releases on their own breath; between contractions
    # they can notice the next tread, each other, and the bystander.
    brace=(bad>(.59 if i==0 else .72)) or (eff>.86 and breath>(.81 if i==0 else .87)) or (u<.46 and eff>.5 and breath>.57)
    pp=P.Pose(expr='wince' if brace else ('deadpan' if n=='hassan' and gl>.33 else 'tracking'),
        gaze=(inward*(.55-.9*gl),mix(.72,-.45,gl)-.09*breath),blink=eyeframe(t,1.2*i),head=-lean*.62+inward*(2.2*breath-4.8*gl+5*bad),
        turn=inward*(.38-.56*gl),lean=lean,shift=-inward*(.007+.008*bad)+.007*sway,squat=squat,hip_roll=-direction*1.8*sway+inward*bad*2.9,
        mouth=.24*bad,grips={hand:goal},kinds={hand:'grip','left':'fist' if eff>.35 else 'open'},wrist={hand:-inward*(12+6*eff),'left':inward*(8+6*sway)},
        knees={s:(direction,-.4 if s=='right' else .19) for s in (hand,'left')},elbows={hand:(-inward*.43,.95),'left':(-inward*.5,.9)})
    root=anchor_space if isinstance(anchor_space,(float,int)) else None
    path=ground if foot_path is None else foot_path
    if isinstance(path,StairGround):
        # Rotation/tilt move the ends of the load even if its centre stops. A
        # planted actor cannot inherit that centre displacement: this fixed
        # world lattice gives each carrier an actual next step and prevents
        # feet snapping up a whole tread when camera travel crosses 3 pixels.
        root=path.points[0][0] if root is None else root
        pp.feet,st=foot_plan(n,f,x0,path,h,x0-root,direction,lag,1.,root)
    else:
        pp.feet,st=foot_plan(n,f,x0,path,h,travel,direction,lag,walk,root)
    x,err=_fit(A,x0,Y,h,pp,goal,hand)
    sh=add((x,Y),body_joint(A,'shoulder_left',pp,h));pp.hands['left']=(sh[0]-inward*h*(.049+.040*bad+.029*gl),sh[1]+h*(.174-.055*bad-.03*eff))
    return ActorBlock(n,x,Y,h,pp,f,hand,goal,err.get(hand+'_hand',0.),st,{s:err[s] for s in pp.feet})

def carry_pair(grips,ground,h,t,travel=0.,direction=1,lift=1.,effort=.75,setback=0.,glance=0.,
               names=('amin','hassan'),foot_path=None,anchor_space=None,walk=1.):
    grips=_anchor_pair(grips)
    return tuple(_one(names[i],1 if i==0 else -1,g,_idx(ground,i),_idx(h,i),t,_idx(travel,i),direction,_idx(lift,i),_idx(effort,i),_idx(setback,i),_idx(glance,i),_idx(foot_path,i),_idx(anchor_space,i),_idx(walk,i),i) for i,g in enumerate(grips))

def prestage_load(base,width,angle=0.,yaw=0.,ground=0.,h=100.,lift=1.,names=('amin','hassan'),cushion_visible=True):
    """Author a feasible carrier band BEFORE locking the prop. Never move a grip after drawing."""
    from p3_props import anchors3
    hs=[_idx(h,j) for j in range(2)];gs=[_idx(ground,j) for j in range(2)];xx,yy=base;d=angle;u=cl(lift)
    for i in range(9):
        a=anchors3('sofa',(xx,0.),width,d,yaw,cushion_visible=cushion_visible);q=_anchor_pair(a)
        ys=[_ground(gs[j],q[j][0]+(-1 if j==0 else 1)*(.304 if names[j]=='amin' else .308)*hs[j]) for j in range(2)]
        lo=[ys[j]-hs[j]*(.452+.010*(1-u))-q[j][1] for j in range(2)]
        hi=[ys[j]-hs[j]*(.144+.062*u)-q[j][1] for j in range(2)]
        if max(lo)<=min(hi)+.05:break
        if i==8:break
        err=max(0.,lo[1]-hi[0])-max(0.,lo[0]-hi[1])
        span=max(.14*width,abs(q[1][0]-q[0][0]));d=cl(d+.9*err/span*180/math.pi,-54,54)
    A=max(lo);B=min(hi);b=(xx,cl(yy,A,B) if A<=B else (A+B)*.5)
    return b,d,anchors3('sofa',b,width,d,yaw,cushion_visible=cushion_visible)

def walk_block(n,x,ground,h,t,travel=0.,direction=1,walk=1.,flip=None,effort=.28,glance=0.,start_x=None,pose=None,**kw):
    """Non-carrier gait and counter-swing, world-locked contacts when x follows travel."""
    f=direction<0 if flip is None else flip;A=anatomy(n,f);h=float(h);d=1 if direction>=0 else -1;Y=_ground(ground,x)
    dt=2*math.pi*travel/(h*{'amin':.246,'hassan':.166,'souad':.178,'taher':.27}.get(n,.22))
    sway=math.sin(dt)*cl(walk);idle=math.sin(t*1.8)
    p=pose or P.Pose(expr=kw.get('expression',kw.get('expr','tracking' if glance<.7 else 'deadpan')),gaze=(d*(.75-.99*glance),-.1-.28*glance),head=-d*(.7+2.3*sway)+idle*.6,turn=d*(.22-.43*glance),
        lean=d*(1.7+effort*2.1)+1.3*sway,hip_roll=-d*2.4*sway,shift=.009*sway,squat=.016+.01*(1-math.cos(2*dt))*walk,
        blink=eyeframe(t,.5),knees={'left':(d,.2),'right':(d,.2)},elbows={'left':(-d,1),'right':(-d,1)})
    p.feet,st=foot_plan(n,f,x,ground,h,travel,d,0.,walk,start_x)
    xx,e=_fit(A,x,Y,h,p)
    for j,s in enumerate(('left','right')):
        sh=add((xx,Y),body_joint(A,'shoulder_'+s,p,h));k=-1 if j else 1
        p.hands[s]=(sh[0]+d*(k*.094*sway-.02)*h,sh[1]+(.169-.021*abs(sway))*h)
    return ActorBlock(n,xx,Y,h,p,f,foot_states=st,feet_error=e)

def seated_block(n,seat,h,t=0.,settle=1.,flip=False,stand_xy=None,glance=0.,effort=.0,**kw):
    """Set registered hip midpoint on the cushion; knees, wrists and head act independently."""
    settle=kw.get('drop',kw.get('amount',settle));comfort=cl(kw.get('comfort',0.))
    A=anatomy(n,flip);ss=sm(settle);seat=xy(seat);sgn=-1 if flip else 1;h=float(h)
    p=P.Pose(expr=kw.get('expr','deadpan' if n=='hassan' else 'sheepish'),blink=eyeframe(t,.4),turn=sgn*(.25-.12*glance),
        gaze=(sgn*.32,-.19+.07*math.sin(1.2*t)),hip_roll=0.,lean=-sgn*((7.2+4.2*comfort)*ss+2.4*math.sin(t*.5)*ss),head=sgn*(2+1.9*comfort)*ss,shift=-sgn*.012*ss,
        knees={'left':(sgn,-.3),'right':(sgn,-.5)},elbows={'left':(-sgn,.5),'right':(-sgn,.7)})
    xb=seat[0]-(A['base'][0]+p.shift)*h;yb=seat[1]-A['base'][1]*h
    if stand_xy is None:stand_xy=(xb-sgn*.045*h,yb-.125*h)
    x=mix(stand_xy[0],xb,ss);Y=mix(stand_xy[1],yb,ss)
    for j,s in enumerate(('left','right')):
        hip=add((x,Y),body_joint(A,'hip_'+s,p,h));r=A['leg_'+s]*h
        p.feet[s]=(hip[0]+sgn*r*(.24+.21*j)*ss,hip[1]+r*mix(.97,(.71+.035*j),ss))
        sh=add((x,Y),body_joint(A,'shoulder_'+s,p,h));ra=A['arm_'+s]*h
        p.hands[s]=(sh[0]+sgn*ra*(.45 if j else -.35)*ss,sh[1]+ra*(.76 if j else .70))
    return ActorBlock(n,x,Y,h,p,flip,seat=seat)

def draw_block(frame,b):
    r=P.draw_actor(frame,b.name,b.x,b.ground,b.h,b.pose,b.flip);A=anatomy(b.name,b.flip)
    r['soles']={s:(p[0],p[1]+A['sole_'+s]*b.h) for s,p in r['ankles'].items()}
    r['grip_error']=math.dist(r['grips'][b.hand],b.target) if b.hand and b.target is not None else 0.
    r['feet_error']={s:math.dist(p,b.pose.feet[s]) for s,p in r['ankles'].items() if s in b.pose.feet}
    r['seat_error']=math.dist(tuple((r['hips']['left'][i]+r['hips']['right'][i])/2 for i in range(2)),b.seat) if b.seat else None
    return r

def composite_block(frame,cinema,b,shadow=.88,wrap=.36):
    ox=int(b.x-.76*b.h)-4;oy=int(b.ground-1.25*b.h)-4
    tile=Image.new('RGBA',(max(4,int(1.52*b.h)+10),max(4,int(1.58*b.h)+10)))
    r=draw_block(tile,b.moved(-ox,-oy));feet=[add(q,(ox,oy)) for side,q in r['soles'].items() if b.foot_states.get(side,{}).get('state','plant')=='plant']
    if not feet:feet=[add(q,(ox,oy)) for q in r['soles'].values()]
    cinema.actor(frame,tile,(ox,oy),feet=feet,shadow=shadow if b.seat is None else 0.,wrap=wrap)
    out={k:{s:add(p,(ox,oy)) for s,p in r[k].items()} for k in ('grips','wrists','ankles','shoulders','hips','knees','soles')}
    out.update(neck=add(r['neck'],(ox,oy)),grip_error=r['grip_error'],feet_error=r['feet_error'],seat_error=r['seat_error'],residual=r['grip_error'])
    def restamp(*args):
        # restamp('right') on original frame, or restamp(dst,'right') / restamp('right',dst).
        if len(args)==1:dst=frame;s=args[0]
        elif isinstance(args[0],str):s,dst=args
        else:dst,s=args
        palm=Image.new('RGBA',tile.size);r['restamp'](palm,s);bb=palm.getbbox()
        if bb:dst.alpha_composite(palm.crop(bb),(ox+bb[0],oy+bb[1]))
    def foreground(amount=1.,dst=None):
        # The near end of a yawing load lies BETWEEN its near carrier and the
        # far carrier. Reuse this exact tile, material, pose and camera, without a
        # second contact or cast shadow; no second expensive rig evaluation.
        level=cl(amount)
        if level<=.001:return
        dst=frame if dst is None else dst
        if level>=.999:cinema.actor(dst,tile,(ox,oy),feet=[],shadow=0.,wrap=wrap);return
        small=Image.new('RGBA',tile.size);cinema.actor(small,tile,(0,0),feet=[],shadow=0.,wrap=wrap)
        box=small.getbbox()
        if box:
            layer=small.crop(box);layer.putalpha(layer.getchannel('A').point([int(z*level+.5) for z in range(256)]))
            dst.alpha_composite(layer,(ox+box[0],oy+box[1]))
    out['restamp']=restamp;out['foreground']=foreground
    return out
