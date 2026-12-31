"""Original internal benchmark: The tiny surprise. 15s, 24 unique fps.
Reuse existing approved Studio painterly Tangier plate, actor rig, native stage.
No reference pixels, dialogue, music, or protected expressions in original output.
"""
import os,sys,math,functools,time,json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
ROOT=Path(os.environ['STUDIO_NATIVE_ROOT']).resolve(strict=True)
sys.path[:0]=[str(ROOT),str(ROOT/'project/sky-proof')]
import film_s09_s10 as L
import film_shared as F
import opening as O
import animatic_s02 as A
from native_layered import stage_worker
import numpy as np
from expressive_art import install
install(F,O)
E=F.E; mix=F.mix
ST=stage_worker(F,O,A,L)
G=620
BOX_X=625; BOX_Y=447
DURATION=15
CUTS=[(0,1.05,'impatient'),(1.05,2.4,'establish'),(2.4,4.9,'arrival'),(4.9,5.75,'over-shoulder'),(5.75,7.15,'delivery'),(7.15,8.8,'insert'),(8.8,9.8,'reaction'),(9.8,10.9,'exchange'),(10.9,13,'catch'),(13,13.4,'payoff'),(13.4,14.4,'deadpan'),(14.4,15,'payoff')]
def smooth(t,a,b):return E(t,a,b)
def pulse(t,c,w):return E(t,c-w,c)*(1-E(t,c,c+w))
def po(n,t,expr='tracking',gaze=(0,0),head=0,lean=0):
    return F.pose(expr=expr,gaze=gaze,head=head,lean=lean,blink=O.blink(t,1.3 if n=='amina' else 4.3,12.6),mouth=0)
def hand(q,s,xy,angle=0,kind='grip'):
    q.grips[s]=xy;q.kinds[s]=kind;q.wrist[s]=angle
@functools.lru_cache(maxsize=1)
def table():
    z=Image.new('RGBA',(500,382));d=ImageDraw.Draw(z)
    ink=(85,52,40,255);wood=(150,91,50,255);gold=(224,171,92,255)
    # Foreshortened inlaid carved walnut tea stand; front and rear legs separate.
    for i,x in enumerate((91,391)):
        d.polygon([(x-14,125),(x+15,125),(x+8,319),(x-10,340)],fill=(102,65,45,255),outline=ink,width=6)
    for x in (67,408):
        d.polygon([(x-19,161),(x+22,161),(x+14,358),(x-1,371),(x-13,361)],fill=wood,outline=ink,width=7)
        d.line([(x,181),(x,338)],fill=gold,width=4)
    d.ellipse((20,79,480,205),fill=(94,57,42,255),outline=ink,width=8)
    d.ellipse((20,57,480,180),fill=wood,outline=ink,width=9)
    d.ellipse((34,68,466,164),fill=(186,122,65,255),outline=gold,width=6)
    d.ellipse((64,82,436,150),outline=(116,70,47,255),width=6)
    for j in range(12):
        a=j*math.tau/12;x=250+171*math.cos(a);y=117+33*math.sin(a)
        d.polygon([(x-7,y),(x,y-4),(x+7,y),(x,y+4)],fill=gold)
    d.line([(76,179),(418,179)],fill=(195,132,76),width=5)
    return z
@functools.lru_cache(maxsize=10)
def box(lid=0):
    z=Image.new('RGBA',(380,290));d=ImageDraw.Draw(z);ink=(83,51,42,255)
    d.polygon([(42,149),(286,149),(340,109),(98,109)],fill=(242,210,151),outline=ink,width=6)
    d.polygon([(42,149),(286,149),(286,254),(42,254)],fill=(158,91,57),outline=ink,width=7)
    d.polygon([(286,149),(340,109),(340,211),(286,254)],fill=(108,66,47),outline=ink,width=7)
    d.line([(52,165),(275,165)],fill=(237,180,95),width=6)
    d.rounded_rectangle((133,171,198,230),radius=10,fill=(224,170,90),outline=ink,width=5)
    d.ellipse((155,190,176,211),fill=(103,65,44))
    # Lid rotates visibly around fixed back edge; front edge rises.
    dy=lid*16
    d.polygon([(43,143-dy),(286,143-dy),(340,107),(98,107)],fill=(192,128,74),outline=ink,width=7)
    d.polygon([(53,133-dy),(274,133-dy),(323,112),(108,112)],fill=(229,166,95),outline=(246,211,142),width=4)
    if lid>2:d.polygon([(49,143),(285,143),(329,112),(95,116)],fill=(71,48,43,255),outline=ink,width=5)
    return z
@functools.lru_cache(maxsize=50)
def butterfly(phase,color):
    z=Image.new('RGBA',(100,80));d=ImageDraw.Draw(z);a=abs(math.sin(phase*.63));w=12+29*a
    c=[(244,188,69,255),(240,115,93,255),(87,185,177,255)][color%3]
    d.polygon([(49,37),(49-w,5),(10,24),(49,48)],fill=c,outline=(123,73,43,255),width=3)
    d.polygon([(51,37),(51+w,5),(90,24),(51,48)],fill=c,outline=(123,73,43,255),width=3)
    d.polygon([(49,40),(49-w*.68,72),(21,61)],fill=c,outline=(123,73,43,255),width=3)
    d.polygon([(51,40),(51+w*.68,72),(79,61)],fill=c,outline=(123,73,43,255),width=3)
    d.line((50,24,50,62),fill=(92,53,38),width=5)
    return z
def flutter(t,i):
    start=8.04+i*.14;u=max(0,t-start);a=1-math.exp(-u*2.3)
    x=BOX_X+(i-2.5)*58*a+25*math.sin(u*3.1+i)*a
    y=BOX_Y-20-(90+13*i)*a+22*math.sin(u*4.2+i)*a
    if i==2 and t>=11.1:
        v=E(t,11.1,12.4);x,y=mix((x,y),(808,467),v)
    return x,y
def frame(t):
    F.wardrobe('home');O.YAW.update(asma=.65,hiba=.65,amina=.65)
    shot=next(s for a,b,s in CUTS if a<=t<b)
    with ST.scope():
        cin=F.cinema('courtyard.png');im=cin.start()
        # Amina has the room, Hiba awaits at table; Asma enters from the left.
        ax=420; hx=865; mx=1045
        pp=po('asma',t,'happy' if t>12.4 else 'tracking',(.75,-.2),-3)
        if t<2.4: ax=-135
        elif t<4.9:
            ax,pp,stance=F.walk('asma',t,2.4,4.95,310,535,G,320,False);pp.expr='tracking';pp.gaze=(.8,-.1)
        else:ax=535
        # Weight and clear anticipation at hand contact, then release.
        u=E(t,4.95,6.2)
        pp.lean=4+10*u*(1-E(t,6.2,7.05)) if t>=4.95 else pp.lean
        if 4.95<=t<7.05:pp.squat=.038*E(t,4.95,6.0)*(1-E(t,6.2,7.05));pp.shift=.025*E(t,5.3,6.1)*(1-E(t,6.2,7.05))
        carry=(ax+44,458+320*float(pp.squat)*.30+2*math.sin(t*math.tau*2.35))
        loc=mix(carry,(BOX_X,BOX_Y),u) if t<6.2 else (BOX_X,BOX_Y)
        grip_active=1-E(t,6.25,6.7)
        if t<6.7:
            left_active=grip_active*(1-E(t,4.95,5.55))
            hand(pp,'left',mix((ax-45,522),(loc[0]-37,loc[1]+22),left_active),0)
            hand(pp,'right',mix((ax+52,522),(loc[0]+32,loc[1]+22),grip_active),12)
        if 7.1<=t<8.2:
            w=E(t,7.12,7.65)*(1-E(t,8.0,8.2))
            hand(pp,'right',mix((ax+52,522),(BOX_X-5,BOX_Y-11),w),-28,'open')
        # Reactions use independent timing, eye target and body weight.
        hs=pulse(t,8.88,.47);ms=pulse(t,9.15,.62)
        hp=po('hiba',t,'shocked' if 8.3<t<11.5 else 'happy' if t>=12.35 else 'tracking',(-.75,-.35),-5-13*hs,9*hs)
        if 8.55<=t<9.45:
            hx,gp,_=F.walk('hiba',t,8.55,9.45,865,922,G,324,True);hp.feet=gp.feet;hp.knees=gp.knees;hp.shift=gp.shift
        elif 9.45<=t<10.95:hx=922
        elif 10.95<=t<11.65:
            hx,gp,_=F.walk('hiba',t,10.95,11.65,922,865,G,324,True);hp.feet=gp.feet;hp.knees=gp.knees;hp.shift=gp.shift
        hp.squat=.11*hs;hp.shift=.045*hs
        mp=po('amina',t,'shocked' if 8.5<t<11.5 else 'happy' if t>=12.5 else 'tracking',(-.8,-.4),-4-9*ms,7*ms)
        mp.squat=.09*ms;mp.shift=.035*ms
        if 13.1<t<14.3:mp.expr='deadpan';mp.head=3*E(t,13.2,13.65);mp.gaze=(.1,-.9)
        if 14.3<=t:mp.expr='happy';mp.head=-5*E(t,14.3,14.65)
        if t<2.4:
            # Immediate hook: Hiba impatiently taps the empty tea table, then looks to the arch.
            z=E(t,0,.24)*(1-E(t,1.1,1.45)); tap=.0
            for c in (.38,.82):tap=max(tap,pulse(t,c,.16))
            hand(hp,'right',mix((hx-45,522),(779,475+7*tap),z),-92,'open');hp.head=-7*z;hp.expr='deadpan' if t<1.1 else 'tracking';hp.gaze=(-.8,.6 if t<1.05 else -.25)
            mp.head=4*pulse(t,.95,.6);mp.gaze=(-.9,-.2);mp.expr='tracking'
        if t>8.35 and t<10.95:
            z=E(t,8.35,8.95)*(1-E(t,10.6,10.95))
            hand(hp,'right',mix((hx-48,527),(hx-68,465),z),-35,'open')
            hand(hp,'left',mix((hx+45,527),(hx+68,465),z),32,'open')
            if ms>.02:hand(mp,'right',mix((mx-40,530),(mx-63,465),ms),40,'open')
        if 8.1<t<11.1:
            hp.gaze=(-.85,-.8);mp.gaze=(-.85,-.7);pp.gaze=(.8,-.8)
        if 12.4<t<13.0:pp.expr='tracking'
        if 9.8<=t<10.9:
            # Glance exchange without simultaneous expression switching.
            hp.gaze=(.85,-.08);hp.head=8*E(t,9.8,10.15);hp.expr='sheepish' if t>=10.32 else 'shocked'
            mp.gaze=(-.85,-.08);mp.head=-6*E(t,10,10.35);mp.expr='deadpan' if t>=10.35 else 'shocked'
        if t>=11.1:
            v=E(t,11.1,12.4);w=1-E(t,13.8,14.75)
            hand(hp,'right',mix((hx-45,526),(808,467),v*w),-20,'open')
            hp.head=-7*math.sin((t-12.25)*4)*E(t,12.3,12.8);hp.gaze=(-.7,-.2)
            pp.head=4*math.sin((t-12.5)*6)*E(t,12.5,13.0)
        # Rear actor then table then foreground performers to preserve occlusion.
        F.ground(im,'amina',mx,G-14,325,mp,True,cin)
        F.prop(im,table(),(665,523),(245,202))
        if t>=5.75:
            sh=Image.new('RGBA',(100,35));d=ImageDraw.Draw(sh);d.ellipse((4,6,96,29),fill=(54,30,25,int(125*E(t,5.75,6.2))));sh=sh.filter(ImageFilter.GaussianBlur(6));F.prop(im,sh,(BOX_X,480),(100,20))
        
        hr=F.ground(im,'hiba',hx,G,324,hp,True,cin)
        # Asma walks with box. Box is placed once; hand coordinates follow same world anchor.
        if shot!='over-shoulder':
            ar=F.ground(im,'asma',ax,G,320,pp,False,cin)
            if t<6.2 and t>=2.4:
                F.prop(im,box(0),loc,(114,87))
                if t<5.55:ar['restamp'](im,'left')
                ar['restamp'](im,'right')
            if t>=6.2:
                F.prop(im,box(min(6,int(E(t,7.48,8.02)*7))),(BOX_X,BOX_Y+3*pulse(t,6.27,.13)),(114,87))
                if 6.2<=t<6.7:ar['restamp'](im,'right')
                if 7.1<=t<8.2:ar['restamp_arm'](im,'right')
        # Paper butterflies in front, lightly warm, never duplicate reference art.
        if shot=='over-shoulder':
            # Distinct receiver close-up with foreground shoulder silhouette; actor stands in front of camera, not a mirrored plate.
            fore=Image.new('RGBA',(224,420));d=ImageDraw.Draw(fore);d.ellipse((12,0,219,223),fill=(55,31,28),outline=(73,37,31),width=8)
            for xx,yy,r in [(40,37,35),(80,21,38),(128,20,39),(170,37,34)]:d.ellipse((xx-r,yy-r,xx+r,yy+r),fill=(65,37,29),outline=(73,37,31),width=5)
            d.rounded_rectangle((27,183,220,420),radius=65,fill=(44,112,114),outline=(73,37,31),width=8);d.arc((38,198,203,380),180,320,fill=(102,160,151),width=9)
            F.prop(im,fore,(309,570),(400,750))
            
        if t>=8.04:
            for i in range(6):
                if t<8.04+i*.14:continue
                if i==2 and t>12.4:xy=hr['grips']['right']
                elif i==3 and t>13.0:
                    q=E(t,13.0,13.55);xy=mix(flutter(t,i),(mx+11,337),q)
                else:
                    xy=flutter(t,i)
                    if t>11.5:xy=(xy[0]+(i-2.5)*20*(t-11.5),xy[1]-55*(t-11.5))
                F.prop(im,butterfly(int(t*16)%20,i%3),xy,(38,30),int(14*math.sin(t*3+i)))
        # Deliberate editorial ladder, camera push subtle (all 16:9).
        crop={'impatient':(668,229,1228,544),'establish':(0,0,1280,720),'arrival':(300,180,1260,720),
              'over-shoulder':(352,197,1120,629),'delivery':(345,211,1145,661),'insert':(475,306,795,486),
              'reaction':(664,216,1240,540),'exchange':(760,236,1200,483),'catch':(404,210,1140,624),
              'payoff':(420,208,1140,613),'deadpan':(827,233,1243,467)}[shot]
        if shot!='establish':im=F.crop(im,crop)
        return im.convert('RGB').resize((1920,1080),Image.Resampling.LANCZOS),shot
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--frames',nargs='*',type=int);p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=360);p.add_argument('--out',default='frames');a=p.parse_args()
    out=Path(a.out);out.mkdir(exist_ok=True,parents=True);start=time.monotonic()
    for i in a.frames if a.frames is not None else range(a.start,a.end):
        f=out/f'{i:04d}.jpg'
        if f.is_file():continue
        im,s=frame(i/24);im.save(f,quality=95,subsampling=0)
        if i%24==0:print(i,s,round(time.monotonic()-start,1),flush=True)
