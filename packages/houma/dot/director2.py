#!/usr/bin/env python3
"""Houma: Light Tea — native cinematic shot director, 24 fps. Local only."""
from __future__ import annotations
import os,sys,math,time,json,argparse,subprocess
from pathlib import Path
from functools import lru_cache
from collections import OrderedDict
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
import performance as P
from performance import Pose
from props2 import draw_prop, anchors, draw_drip, draw_puddle, draw_window_rain, draw_stream, draw_contact_shadow, draw_canopy_bead
from character_look import install, set_light
from character_faces import mount
from cinema2 import CinemaFrame
ROOT=Path(os.environ.get('HOUMA_ASSETS') or Path(__file__).resolve().parents[1]); ART=ROOT/'art' if (ROOT/'art').is_dir() else ROOT.parent/'art'; FPS=24; SECONDS=72; N=FPS*SECONDS
FONT='/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf'
CUES=[(4.25,6,'hassan','تقيل ولا خفيف؟'),(6.25,8.25,'amin','خفيف شوية، عافاك.'),(8.75,10.75,'hassan','عندي الشتا كتبقى برا.'),(12.75,15.25,'amin','ماشي خفيف لهاد الدرجة.'),(18,19.5,'amin','خليها ليا.'),(22.25,24,'hassan','شفتي؟ حبسات.'),(26.75,29,'amin','غير كندور كترجع!'),(30,31.75,'souad','ما تدورش.'),(36,37.25,'hassan','وأنا؟'),(38,40.25,'amin','نتا ما طلبتيش أتاي.'),(43.25,45,'souad','ميلها شوية.'),(46.5,48.5,'souad','راه حبسات برا.'),(50.75,53,'taher','باقي غير هاد النعناع.'),(54.5,56.75,'taher','حسن! عاود عمّرها ليا.'),(61,63.25,'hassan','ها الما ديالك، آ السي الطاهر.'),(69.5,70.875,'hassan','وها الخفيف.')]
def smooth(a):a=max(0.,min(1.,a));return a*a*(3-2*a)
def e(t,a,b):return smooth((t-a)/max(.001,b-a))
def p(t,a,b,c):return e(t,a,b)*(1-e(t,b,c))
def mix(a,b,v):return a+(b-a)*v
def xy(a,b,v):return tuple(mix(x,y,v) for x,y in zip(a,b))
def cue(t):return next((q for q in CUES if q[0]<=t<q[1]),None)
def caption(frame,t):
    q=cue(t)
    if not q:return
    W,H=frame.size; V=H>W; d=ImageDraw.Draw(frame); fn=ImageFont.truetype(FONT,42 if not V else 40)
    w=d.textlength(q[3],font=fn,direction='rtl',language='ar');y=H-(130 if V else 85)
    d.rounded_rectangle((W/2-w/2-22,y-9,W/2+w/2+22,y+55),radius=17,fill=(18,24,28,235))
    d.text((W/2,y+1),q[3],font=fn,direction='rtl',language='ar',anchor='mt',fill=(251,238,202))

def findplate(*names):
    for n in names:
        if (ART/n).is_file():return ART/n
    if os.environ.get('HOUMA_PREVIEW')=='1':
        for n in names:
            q=ART/n.replace('.jpg','_preview.jpg').replace('.png','_proof.png')
            if q.is_file():return q
    raise FileNotFoundError(names)

class Film:
    def __init__(self,vertical=False):
        self.V=vertical; self.W,self.H=(1080,1920) if vertical else (1920,1080); self.size=(self.W,self.H)
        self.caches=OrderedDict(); self.light=None; self.plates={}; mount(P); install(P,preset='cafe')
        suf='V' if vertical else 'H'
        self.paths={'street':findplate(f'exterior_street_{suf}.jpg',f'exterior_street_{suf}.png',*([f'exterior_terrace_{suf}.jpg'] if os.environ.get('HOUMA_PREVIEW')=='1' else [])), 'terrace':findplate(f'exterior_terrace_{suf}.jpg',f'exterior_terrace_{suf}.png'), 'cafe':findplate('cafe_portrait.png' if vertical else 'cafe_wide.png')}
        for name,pa in self.paths.items():
            plate=Image.open(pa).convert('RGBA');
            if os.environ.get('HOUMA_PREVIEW')=='1':plate=plate.resize(self.size,Image.Resampling.LANCZOS)
            assert plate.size==self.size,(name,plate.size,self.size)
            self.plates[name]=CinemaFrame(plate,preset=name if name!='cafe' else 'cafe',light=(-.7,-1))
        if vertical:
            self.base={'amin':(.42,.83,.325),'hassan':(.81,.82,.30),'souad':(.21,.75,.275),'taher':(.50,.80,.39)}
            self.center=.69;self.table_ground=.82;self.tw=.36;self.prop_scale=.68
        else:
            self.base={'amin':(.40,.86,.55),'hassan':(.72,.86,.55),'souad':(.87,.81,.46),'taher':(.53,.82,.57)}
            self.center=.54;self.table_ground=.86;self.tw=.18; self.prop_scale=1.
        # Native per-format layout; scene coordinates are never inferred from a crop.
        config=ART/'cafe_anchors.json'
        if config.exists():
            try:self.cafe_contract=json.loads(config.read_text())
            except Exception:self.cafe_contract={}
        else:self.cafe_contract={}
    def coord(self,rank):return rank[0]*self.W,rank[1]*self.H
    def _pose_key(self,v):
        if isinstance(v,dict):return tuple(sorted((k,self._pose_key(x)) for k,x in v.items()))
        if isinstance(v,(tuple,list)):return tuple(self._pose_key(x) for x in v)
        if isinstance(v,(float,int)):return round(float(v),2)
        return v
    def act(self,frame,cinema,name,position,pose,flip=False):
        x,y,h=position; W,H=self.W,self.H; h=round(h,1); sc=h/600; ox=x-420*sc;oy=y-690*sc
        def cv(q):return ((q[0]-ox)/sc,(q[1]-oy)/sc)
        pose=Pose(**{**pose.__dict__,'hands':{k:cv(v) for k,v in pose.hands.items()},'grips':{k:cv(v) for k,v in pose.grips.items()},'feet':{k:cv(v) for k,v in pose.feet.items()}})
        for a,s in [('blink',.25),('head',.75),('lean',.75),('shift',.006),('squat',.006),('turn',.1),('mouth',.25)]:
            setattr(pose,a,round(getattr(pose,a)/s)*s)
        for a in ('grips','hands','feet'):
            setattr(pose,a,{k:tuple(round(v/3)*3 for v in q) for k,q in getattr(pose,a).items()})
        pose.gaze=tuple(round(v/.125)*.125 for v in pose.gaze)
        k=(name,self.light,flip,h,self._pose_key(pose.__dict__))
        found=self.caches.get(k)
        if found is None:
            tile=Image.new('RGBA',(840,780)); result=P.draw_actor(tile,name,420,690,600,pose,flip); bb=tile.getbbox()
            body=tile.crop(bb).resize((max(1,round((bb[2]-bb[0])*sc)),max(1,round((bb[3]-bb[1])*sc))),Image.Resampling.LANCZOS)
            found=result,body,bb; self.caches[k]=found
            while len(self.caches)>65:self.caches.popitem(last=False)
        else:self.caches.move_to_end(k)
        result,body,bb=found; xx=round(ox+bb[0]*sc); yy=round(oy+bb[1]*sc)
        feet=[(ox+z[0]*sc,oy+z[1]*sc) for z in result['ankles'].values()]
        cinema.actor(frame,body,(xx,yy),feet=feet,shadow=.9,wrap=.32)
        def restamp(side):
            tile=Image.new('RGBA',(840,780));result['restamp'](tile,side);b=tile.getbbox()
            if b:frame.alpha_composite(tile.crop(b).resize((max(1,round((b[2]-b[0])*sc)),max(1,round((b[3]-b[1])*sc))),Image.Resampling.LANCZOS),(round(ox+b[0]*sc),round(oy+b[1]*sc)))
        return {**{key:{s:(ox+v[0]*sc,oy+v[1]*sc) for s,v in result[key].items()} for key in ('grips','wrists','ankles')},'restamp':restamp}
    def pose(self,name,t,expr='neutral',gaze=(0,0),**kw):
        # Eyelids follow deterministic nonperiodic blink windows; subtle expressive
        # breathing and deliberate gaze shift are distinct from body bobbing.
        offset={'amin':.23,'hassan':1.1,'souad':2.0,'taher':.7}[name]; b=abs(((t+offset)%4.67)-2.03)
        blink=max(0,1-b/.119); q=cue(t); mouth=.0
        if q and q[2]==name and expr in ('neutral','tracking','deadpan','sheepish','wince'):
            # Editorially timed illustrative emphasis only, not phoneme/lip sync.
            u=p(t,q[0],min(q[1]-.14,q[0]+.19),q[1]);mouth=u*(.30+.32*abs(math.sin(t*8.0)))
        kw.setdefault('turn',.5*gaze[0]);return Pose(expr=expr,gaze=gaze,blink=blink,mouth=mouth,**kw)
    def start(self,scene):
        name='terrace' if scene!='cafe' else 'cafe'
        if self.light!=name:set_light(P,name);self.light=name;self.caches.clear()
        c=self.plates[scene];return c.start(),c
    def shot(self,t):
        if t<4:return 'street'
        if 49<=t<57 or 65<=t<68:return 'terrace'
        return 'cafe'
    def exterior(self,t,frame,cinema):
        W,H=self.W,self.H
        if t<4:
            # Directional rain; warm shop windows stay visible through it.
            draw_window_rain(frame,(0,0,W,H),t,strength=.53)
            try:
                from exterior_weather import wet_cobbles
                wet_cobbles(frame,t,intensity=.8)
            except ImportError:pass
            return frame
        # Terrace shot: visible planter, can and returning water. Keep the reveal
        # one continuous screen geography; the can moves below the balcony edge.
        name='taher'; px,py,hh=self.base[name]; x,y,h=px*W,py*H,hh*H
        pot=(.80*W,.69*H) if self.V else (.75*W,.66*H)
        cw=.105*W if not self.V else .20*W
        # The pot is a separate live prop if not baked into the plate; the artist
        # may already place a pot at the contract point (use the anchor itself).
        # The hero planter is baked into the 3D plate; do not duplicate it.
        can=(x+.24*h,y-.42*h); pour=(t<53.8 or t>=65)
        tilt=0
        if pour:tilt=31*e(t,49,49.65)*(1-e(t,53.3,53.9)) if t<57 else 31*e(t,65,65.6)
        lowered=p(t,54.2,56.8,58) if t<57 else 0
        can=(can[0],can[1]+lowered*.54*H)
        ag=anchors('can',can,cw,tilt=tilt)
        grip=ag.get('grip',can)
        if lowered<.45:
            pose=self.pose(name,t,'happy' if pour else 'neutral',(.75,.50),head=5*math.sin(t*1.8),lean=4,grips={'right':grip},kinds={'right':'grip'})
        else:pose=self.pose(name,t,'neutral',(0,.75),head=6,lean=4)
        r=self.act(frame,cinema,name,(x,y,h),pose)
        if lowered<.30:
            # Relocate prop to actual solved grip; preserve a visibly secure hold.
            solved=r['grips']['right']; can=(can[0]+solved[0]-grip[0],can[1]+solved[1]-grip[1])
        aa=draw_prop(frame,'can',can,cw,tilt=tilt,fill=.65 if pour else .05,t=t)
        if lowered<.3:r['restamp']('right')
        if pour:
            s=aa.get('spout',can); draw_stream(frame,t,s,(pot[0],pot[1]+.010*H),scale=.82,strength=.75,bow=9)
            try:
                from exterior_weather import mint_overflow
                mint_overflow(frame,t)
            except ImportError:pass
        if lowered>.05:
            d=ImageDraw.Draw(frame);q=aa.get('grip',can);d.line([(x+.20*h,y-.48*h),q],fill=(129,109,75,255),width=max(2,round(W/600)))
        return frame
    def walk(self,name,pos,start,end,target,t):
        """Two alternating physical steps with stationary contact on each stance foot.
        Frame-space ankle targets, derived from the original rig rather than bobbing sprites."""
        x,y,h=pos; u=max(0,min(1,(t-start)/max(.01,end-start))); d=target-x
        m=P.R.MAN['characters'][name]['front'];gl=P.R.ground_local(name);sc=h/gl;nx=m['neck'][0];at=P.R.attach(name)
        newx=x+d*smooth(u); feet={}
        for side,off in [('left',0.),('right',.5)]:
            q=e(u,off,min(1,off+.5)); a=at['ankle_'+side]; lift=.06*h*math.sin(math.pi*q)
            feet[side]=(x+(a[0]-nx)*sc+d*q,y+(a[1]-gl)*sc-lift)
        return (newx,y,h),feet
    def cafe(self,t,frame,cinema):
        W,H=self.W,self.H; c=self.center*W; g=self.table_ground*H; tw=self.tw*W
        if t<46:draw_window_rain(frame,((.06 if self.V else .19)*W,(.36 if self.V else .28)*H,(.36 if self.V else .37)*W,(.53 if self.V else .56)*H),t,strength=.53*(1-e(t,43,46)))
        if 36<t<68:draw_puddle(frame,(c+tw*.72,g-.014*H),tw*.55,t,opacity=.34*e(t,36,42))
        base={n:(a*W,b*H,h*H) for n,(a,b,h) in self.base.items() if n!='taher'}
        feet_override={}
        if 35.45<=t<46.0:
            origin=base['hassan'];target=origin[0]+(.032 if self.V else .043)*W
            base['hassan'],feet_override['hassan']=self.walk('hassan',origin,35.45,36.4,target,t)
        elif 46.0<=t<47.2:
            origin=base['hassan'];x,y,h=origin;base['hassan'],feet_override['hassan']=self.walk('hassan',(x+(.032 if self.V else .043)*W,y,h),46.0,47.2,x,t)
        if 41.9<=t<46.1:
            origin=base['souad'];target=(.49 if self.V else .625)*W
            base['souad'],feet_override['souad']=self.walk('souad',origin,41.9,43.25,target,t)
        elif 46.1<=t<48:
            origin=base['souad'];x,y,h=origin;base['souad'],feet_override['souad']=self.walk('souad',((.49 if self.V else .625)*W,y,h),46.1,48,x,t)
        # Theatre of action: table and glass positions are tied to table surface, not arbitrary overlay.
        tb=anchors('table',(c,g),tw); tp=tb.get('surface',tb.get('top',tb.get('rim',(c,g-.22*H)))); top=tp[1]
        gw=tw*.22; bw=tw*.48; uw=tw*(1.44 if self.V else 1.72); cw=tw*.39
        tea=(c,top); basin=(c,top)
        # Serve the glass; correct tea placed on table at 7.8s. A fussily adjusted
        # glass is established early and repeated at the ending.
        serve=e(t,4.2,7.7); tea=(mix(base['hassan'][0]-.12*base['hassan'][2],c,serve),mix(base['hassan'][1]-.36*base['hassan'][2],top,serve))
        relocated=e(t,16.4,18.5); tea=(mix(tea[0],c-tw*.32,relocated),tea[1]); tea_tilt=0; sip=e(t,70.75,71.25)
        if sip:
            ax,ay,ah=base['amin']; tea=xy(tea,(ax+.07*ah,ay-.63*ah+gw*.90),sip);tea_tilt=-13*sip
        # Basin is held/walked on the table, then lifted; drops stop coincidentally.
        basin_y=mix(g-.08*H,top,e(t,17.2,19.9)); basin_x=mix(base['amin'][0]+.13*base['amin'][2],c,e(t,17.2,19.9))
        lift=p(t,24.6,25.8,28.0)+p(t,28.2,28.8,29.8)+.62*p(t,30,30.4,31.3)
        basin=(basin_x,basin_y-.085*H*min(1,lift)); bt=0
        if 57<=t<65:
            refill=p(t,58.3,59.4,63.3);basin=(mix(c,c+tw*.08,refill),top-.102*H*refill);bt=31*refill
        # Umbrella becomes the object of action, unfolds over the TEA; after the
        # splashing Hassan, Souad redirects the tip to the basin.
        u=e(t,33.0,34.6); ut=11*e(t,42.2,44.8)
        ub=(c-tw*.11,top-.015*H)
        ua=anchors('umbrella',ub,uw,open_frac=u,tilt=ut)
        # The final solve: cup moves left, basin leaves the centre, empty cup under drip.
        if t>=68:
            basin=(mix(c,c+tw*.38,e(t,68,69.1)),top)
            if not sip:tea=(mix(c-tw*.32,c-tw*.35,e(t,68,69.1)),top)
        expr={'amin':'neutral','hassan':'happy','souad':'suspicious'}
        if 11<=t<16:expr['amin']='shocked' if t<12.5 else 'tracking';expr['hassan']='sheepish'
        if 17<=t<33:expr['amin']='happy' if t<24.5 else ('tracking' if t<26.7 else 'wince');expr['hassan']='happy' if t<24.5 else 'deadpan'
        if 33<=t<42:expr['amin']='happy';expr['hassan']='shocked'
        if 42<=t<49:expr['amin']='sheepish';expr['hassan']='wince';expr['souad']='deadpan'
        if 57<=t<65:expr['hassan']='happy';expr['amin']='suspicious'
        if 68<=t:expr['amin']='deadpan' if t<70.8 else 'happy';expr['hassan']='sheepish';expr['souad']='deadpan'
        poses={}
        for n,(x,y,h) in base.items():
            gdir=1 if x<c else -1; look=(gdir*.72,.50)
            if 11.4<=t<12.5 or 46.4<=t<49:look=(gdir*.45,-.85)
            if n=='hassan' and 35<=t<41.8:look=(-.30,-.85)
            if 68<=t:look=(gdir*.7,.35)
            q=cue(t); talking=q and q[2]==n
            head=2.5*math.sin(t*1.6+{'amin':0,'hassan':1,'souad':2}[n])
            head+=(-8 if n=='amin' else 6)*p(t,11.2,12,13.2)
            lean=2*gdir*math.sin(t*1.05) + gdir*(4 if talking else 0)
            if n=='hassan':lean-=10*p(t,35.3,35.7,36.5)
            if n=='amin':lean+=9*p(t,24.6,25.4,26.1)+7*p(t,28.2,28.7,29.3)-8*p(t,11.1,11.45,12.0)
            if n=='souad':lean+=gdir*6*p(t,42.4,43.4,45.1)
            palms={};kinds={}
            inward='right' if n=='amin' else 'left'
            if n=='hassan' and 35.1<=t<42.2:
                tip=ua.get('runoff_right',(c+uw*.30,top-.15*H));palms[inward]=(tip[0]+.025*h,y-.36*h);kinds[inward]='open'
            if n=='hassan' and t<7.7:
                a=anchors('glass',tea,gw,fill=.67);palms[inward]=a.get('grip',tea);kinds[inward]='grip'
            if n=='amin' and 16.4<=t<18.6:
                palms[inward]=anchors('glass',tea,gw,fill=.65).get('grip',tea);kinds[inward]='grip'
            if n=='amin' and 18.6<=t<31.4:
                palms[inward]=anchors('basin',basin,bw,fill=.2).get('left_rim',basin);kinds[inward]='grip'
            if n=='amin' and 33<=t<44.8:
                palms[inward]=ua.get('grip',ub);kinds[inward]='grip'
            if n=='souad' and 42.2<=t<45:
                side='right' if self.V else 'left';tip=ua.get('runoff_right' if not self.V else 'runoff_left',(c,top-.20*H));palms[side]=tip;kinds[side]='open'
            if n=='hassan' and 57.5<=t<63.7:
                palms[inward]=anchors('basin',basin,bw,tilt=bt).get('right_rim',basin);kinds[inward]='grip'
            if n=='amin' and (68<=t<69.1 or sip>0):
                palms[inward]=anchors('glass',tea,gw,tilt=tea_tilt).get('grip',tea);kinds[inward]='grip'
            if n=='hassan' and 69.1<=t<70:
                palms[inward]=(c+tw*.11,top-.025*H);kinds[inward]='open'
            # Small gesture during dialogue when prop is not held.
            if talking and not palms:
                palms[inward]=(x+gdir*.18*h,y-.40*h-.035*h*math.sin(t*6));kinds[inward]='open'
            if n=='souad' and not palms:
                palms={'left':(x-.045*h,y-.32*h),'right':(x+.045*h,y-.34*h)};kinds={'left':'open','right':'open'}
            poses[n]=self.pose(n,t,expr[n],look,head=head,lean=lean,shift=.006*math.sin(t*.9),squat=.018*p(t,11.1,11.5,12.0) if n=='amin' else 0,grips=palms,kinds=kinds,feet=feet_override.get(n,{}))
        # Background actor first, actors in same floor plane; separate table and
        # prop layer masks cover hands only where contact actually occurs.
        r={}
        for n in ('hassan','souad','amin') if 42.0<=t<46.1 and not self.V else ('souad','hassan','amin'):
            r[n]=self.act(frame,cinema,n,base[n],poses[n],flip=False)
        # Moving props obey the solved, actually reachable palm, not the requested
        # target. Objects at rest stay anchored to the table. Blend at release to
        # avoid teleporting a held object back onto a support.
        def attach_to(obj,kind,width,person,side,key,amount=1,tilt=0):
            requested=anchors(kind,obj,width,tilt=tilt)[key];actual=r[person]['grips'][side]
            return (obj[0]+(actual[0]-requested[0])*amount,obj[1]+(actual[1]-requested[1])*amount)
        if t<7.7:tea=attach_to(tea,'glass',gw,'hassan','left','grip',1-e(t,7.25,7.7))
        if 16.4<=t<18.5:tea=attach_to(tea,'glass',gw,'amin','right','grip',p(t,16.4,16.8,18.5))
        if sip:tea=attach_to(tea,'glass',gw,'amin','right','grip',sip,tea_tilt)
        if 18.6<=t<20:basin=attach_to(basin,'basin',bw,'amin','right','left_rim',1-e(t,19.5,20))
        if 24.6<=t<31.4 and lift>0:basin=attach_to(basin,'basin',bw,'amin','right','left_rim',min(1,3*lift))
        if 57.5<=t<63.7:basin=attach_to(basin,'basin',bw,'hassan','left','right_rim',p(t,57.5,58.9,63.7),bt)
        draw_contact_shadow(frame,(c,g-2),tw*.77,opacity=.56)
        draw_prop(frame,'table',(c,g),tw,t=t)
        # Tea saucer is deliberately part of tea composition when available.
        fill=.67 if t<11.5 else .82
        if not sip:draw_prop(frame,'saucer',(tea[0],tea[1]+2),gw*1.29,t=t)
        else:draw_prop(frame,'saucer',(c-tw*.35,top+2),gw*1.29,t=t)
        draw_prop(frame,'glass',tea,gw,fill=fill-.28*sip,tilt=tea_tilt,t=t)
        if sip:r['amin']['restamp']('right')
        if t>=17.2 and t<65:
            draw_prop(frame,'basin',basin,bw,fill=.24+.19*e(t,39,48.5),tilt=bt,t=t)
        elif t>=68:
            draw_prop(frame,'basin',basin,bw*.76,fill=.10,t=t)
        if 33<=t<49:
            if t<44.8:
                # Follow the true solved hand grip where possible. Keep canopy
                # fixed above tabletop, not an arbitrarily floating accessory.
                solved=r['amin']['grips']['right']; req=ua.get('grip',ub); delta=(solved[0]-req[0],solved[1]-req[1]); factor=1-e(t,44.1,44.8);ub=(ub[0]+delta[0]*factor,ub[1]+delta[1]*factor);
            ua=draw_prop(frame,'umbrella',ub,uw,open_frac=u,tilt=ut,t=t)
            if t<44.8:r['amin']['restamp']('right')
        # Hanging watering can arrives by specific cord, then is refilled with
        # captured water. The upper source and lower result are shown via edit.
        if 57<=t<65:
            cy=mix(top-.38*H,top-.005*H,e(t,57,58.3))-.65*H*e(t,63.6,65)
            br=anchors('basin',basin,bw,tilt=bt)['right_rim']; can=(mix(c+tw*.35,br[0],p(t,58.3,59.4,63.3)),max(cy,br[1]+.12*H) if 59.4<=t<62.7 else cy); ca=draw_prop(frame,'can',can,cw,tilt=0,fill=.02+.67*e(t,59.4,62.7),t=t)
            line=ImageDraw.Draw(frame);gr=ca.get('cord',can);line.line([(c+tw*.35,0),gr],fill=(140,108,73,255),width=max(2,round(W/720)))
            if 59.4<=t<62.7:
                draw_stream(frame,t,anchors('basin',basin,bw,tilt=bt)['right_rim'],ca.get('mouth',can),scale=.75,strength=.82,bow=5)
        # Physical drip state follows the terrace water supply. It stops briefly
        # when the can is empty; the bucket itself does not miraculously change weather.
        drip=(11<=t<21.9) or (25.65<=t<28.2) or (28.75<=t<29.6) or (30.4<=t<49) or t>=68
        if t>=68:
            draw_prop(frame,'waterglass',(c,top),gw*.88,fill=.08+.24*e(t,69,72),t=t)
        if drip:
            start=(c,(.192 if self.V else .109)*H); end=anchors('glass',tea,gw).get('rim',tea)
            if t>=68:end=anchors('glass',(c,top),gw*.88).get('rim',(c,top))
            elif t>=17.2:end=(c,anchors('basin',basin,bw,tilt=bt).get('rim',basin)[1]) if abs(basin[0]-c)<bw*.42 else (c,top)
            if 33<=t<49:
                apex=ua.get('tip',(ub[0],ub[1]-.34*H));end=(c,apex[1]+abs(c-apex[0])*.29)
                draw_drip(frame,t,start,end,period=.65,phase=.1,scale=.8,splash=True)
                tip=ua.get('runoff_right',ua.get('right_rim',(ub[0]+uw*.43,ub[1]-.25*H)))
                end2=r['hassan']['wrists']['left'] if t<43.9 else anchors('basin',basin,bw).get('rim',basin)
                if end2[1]<tip[1]+5:end2=(end2[0],tip[1]+10)
                draw_canopy_bead(frame,t,ub,uw,open_frac=u,tilt=ut,side='right',period=.72,phase=.42,scale=.9)
                draw_drip(frame,t,tip,end2,period=.72,phase=.42,scale=1.0,splash=True)
            else:draw_drip(frame,t,start,end,period=.72,phase=.15,scale=.78,splash=True)
        for n,side in [('hassan','left'),('amin','right')]:
            if side in poses[n].grips and ((n=='hassan' and (t<7.7 or 57.5<=t<63.7)) or (n=='amin' and 16.4<=t<31.4)):
                r[n]['restamp'](side)
        # Cup reaches his mouth at payoff; retain anchored hand/eye contact.
        # No synthetic mouth timing; expressions carry silent performance.
        return frame
    def reframe(self,frame,t):
        # Native compositions first. Deliberate insert/cut in the landscape edit,
        # not continuous indiscriminate zoom. Portrait stays on native plate for action.
        W,H=self.W,self.H; z,cx,cy=1.,.5,.5
        if self.V:
            if 11.63<=t<12.75:z,cx,cy=1.40,.75,.61
            elif 52.8<=t<53.65:z,cx,cy=1.36,.80,.72
            elif 4<=t<49 or 57<=t<65 or t>=68:z,cx,cy=1.10,.51,.60
            else:return frame
            cx=max(.5/z,min(1-.5/z,cx));cy=max(.5/z,min(1-.5/z,cy))
            box=(round((cx-.5/z)*W),round((cy-.5/z)*H),round((cx+.5/z)*W),round((cy+.5/z)*H));return frame.crop(box).resize((W,H),Image.Resampling.LANCZOS)
        if 4<=t<11:z,cx,cy=1.13,.52,.62
        if 11<=t<17:z,cx,cy=1.38,.44,.62
        if 11.63<=t<12.75:z,cx,cy=2.45,.54,.61
        if 21.7<=t<24.6:z,cx,cy=1.20,.62,.59
        if 30<=t<33:z,cx,cy=1.42,.72,.54
        if 35.4<=t<42:z,cx,cy=1.15,.57,.54
        if 46.4<=t<49:z,cx,cy=1.32,.67,.46
        if 49<=t<53.9:z,cx,cy=1.08,.59,.55
        if 52.8<=t<53.65:z,cx,cy=1.72,.75,.72
        if 57<=t<63.7:z,cx,cy=1.18,.56,.53
        if 68<=t:z,cx,cy=1.14,.45,.61
        if z==1:return frame
        cx=max(.5/z,min(1-.5/z,cx));cy=max(.5/z,min(1-.5/z,cy))
        box=(round((cx-.5/z)*W),round((cy-.5/z)*H),round((cx+.5/z)*W),round((cy+.5/z)*H));return frame.crop(box).resize((W,H),Image.Resampling.LANCZOS)
    @lru_cache(maxsize=4)
    def foreground(self,path):return Image.open(path).convert('RGBA').resize(self.size,Image.Resampling.LANCZOS)
    def render(self,t):
        if 35.5<=t<38.5:
            idx=int(round(t*FPS))-852; ins=ART/f'insert-{"V" if self.V else "H"}'/f'{idx+1:03d}.png'
            if ins.is_file():
                f=Image.open(ins).convert('RGBA');assert f.size==self.size;caption(f,t);return f.convert('RGB')
        if 11.00<=t<11.625:
            up=ART/('cafe_portrait_up.png' if self.V else 'cafe_up.png')
            if up.is_file():
                f=self.foreground(up).copy(); key='portrait_up' if self.V else 'up'; a=self.cafe_contract.get(key,{}); st=a.get('ceiling_joint',(.50765,.37475)); e1=a.get('fall_12m',(.50971,.78081));draw_drip(f,t-11,self.coord(st),self.coord(e1),period=.68,phase=.10,scale=1.85,splash=False);return f.convert('RGB')
        scene=self.shot(t);f,c=self.start(scene)
        f=self.cafe(t,f,c) if scene=='cafe' else self.exterior(t,f,c)
        if scene!='cafe':
            front=ART/f'exterior_{scene}_{"V" if self.V else "H"}_front.png'
            if front.is_file():f=c.finish(f,self.foreground(front))
        f=self.reframe(f,t);caption(f,t)
        return f.convert('RGB')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--vertical',action='store_true');ap.add_argument('--frame',type=int);ap.add_argument('--start',type=int,default=0);ap.add_argument('--end',type=int,default=N);ap.add_argument('--out',required=True);args=ap.parse_args()
    film=Film(args.vertical);start=time.perf_counter();out=Path(args.out);out.parent.mkdir(parents=True,exist_ok=True)
    if args.frame is not None:film.render(args.frame/FPS).save(out);return
    W,H=film.size;cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','20','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart','-colorspace','bt709',str(out)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(args.start,args.end):
            proc.stdin.write(film.render(i/FPS).tobytes())
            if (i-args.start)%120==0: print(i,'/',args.end,'elapsed',round(time.perf_counter()-start,2),flush=True)
    finally:proc.stdin.close()
    if proc.wait():raise RuntimeError('ffmpeg failed')
    print(json.dumps({'frames':args.end-args.start,'size':film.size,'elapsed':time.perf_counter()-start,'file':str(out)}),flush=True)
if __name__=='__main__':main()
