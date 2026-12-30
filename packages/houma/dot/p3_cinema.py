# EPISODE EXAMPLE (Free Delivery), not a generic engine -- see docs/FREE-DELIVERY-INTEGRATION.md
# Imported 2026-12-25 from Free Delivery canonical snapshot (619-entry final-source.zip,
# sha256 459beed5...), path/config adaptations only; see docs/FREE-DELIVERY-INTEGRATION.md.
"""Houma / Free Delivery — original inked close-up inserts and key art.

Painted feature construction is inherited from Light Tea (cinema2_cover);
registration, paper fold, hand overlap, bracing poses and picture design are
authored for this episode. Logical stage 1280 x 720, raster 1920 x 1080.
Footage is intentionally mute. Director assigns captions, foley, and VO.
"""
from __future__ import annotations
import argparse, hashlib, json, math, random, subprocess, sys, time, functools
from PIL import Image, ImageOps, ImageEnhance, ImageFilter, ImageDraw
import numpy as np
from pathlib import Path
import cinema2_cover as C
from cinema2 import CinemaFrame,poster_finish
from props2 import _convert

import sys as _sys;_sys.path.insert(0,str(Path(__file__).resolve().parent))
import config as _config
ROOT=_config.assets_root() or Path(__file__).resolve().parents[1]; ART=_config.art_dir(); W,H=1920,1080;S=W/1280; FPS=24
P,E,g=C.P,C.E,C.g
DARK='#3e2929'; TOAST='#794933'; PETROL='#234a4a'; CREAM='#fae4ad'
def sm(a,b,t):
    s=min(1,max(0,(t-a)/(b-a)));return s*s*(3-2*s)
def hump(a,b,t):
    if not a<t<b:return 0.
    return math.sin(math.pi*(t-a)/(b-a))**2
def damp(t):
    return math.sin(t*14)*math.exp(-t*4.7) if t>0 else 0
def gr(z,x,y,sc=1,rot=0,sy=None):
    return f'<g transform="translate({x:.3f},{y:.3f}) rotate({rot:.3f}) scale({sc:.5f},{sc if sy is None else sy:.5f})">'+z+'</g>'
def txt(x,y,text,size,fill=PETROL,weight=700,anchor='start',spacing=.4, family='DejaVu Sans'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{family}" font-size="{size}" font-weight="{weight}" letter-spacing="{spacing}" fill="{fill}">{text}</text>'
def rect(x,y,w,h,fill,stroke=None,sw=1,rad=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rad}" fill="{fill}" stroke="{stroke or "none"}" stroke-width="{sw}"/>'
def svgset(q):
    d=C.defs()
    d+=C.gradient('paper',[(0,'#ffedbe'),(35,'#f4dfaa'),(74,'#edd29b'),(100,'#d8ad79')],attrs='x1="8%" x2="95%" y1="0%" y2="100%"')
    d+=C.gradient('flap',[(0,'#bf9b6b'),(6,'#e7cb94'),(20,'#fae6b2'),(82,'#f3daa3'),(100,'#cda87b')],attrs='x1="0%" x2="8%" y1="0%" y2="100%"')
    d+=C.gradient('tealVelvet',[(0,'#9dd5b8'),(14,'#64b1a0'),(46,'#338c81'),(75,'#286e66'),(100,'#22484c')],attrs='x1="5%" x2="76%" y1="2%" y2="97%"')
    d+=C.gradient('tealShade',[(0,'#6ca998'),(24,'#398576'),(70,'#27655e'),(100,'#233e48')],attrs='x1="7%" x2="92%" y1="0%" y2="94%"')
    d+=C.gradient('kilim',[(0,'#ffc87c'),(17,'#de8848'),(59,'#b95934'),(100,'#7a4938')],attrs='x1="14%" x2="84%" y1="0%" y2="100%"')
    d+=C.gradient('brass',[(0,'#73513a'),(18,'#b78246'),(42,'#ffdf83'),(62,'#e3b568'),(100,'#6a4836')],attrs='x1="0%" x2="14%" y1="0%" y2="100%"')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 1280 720"><defs>{d}</defs>{q}</svg>'
def layer(q):
    return _convert(svgset(q).encode('utf8'),W,H)
def composite(im,q):
    im.alpha_composite(layer(q));return im
def bg(which, explicit=None):
    opts={'folded':['p3_street_H.jpg','exterior_street_H.jpg'], 'receipt':['p3_landing_H.jpg','p3_stair_H.jpg','cafe_medium.png'], 'strain':['p3_alley_H.jpg','p3_street_H.jpg','exterior_street_H.jpg'], 'cover':['p3_alley_H.jpg','p3_street_H.jpg','exterior_street_H.jpg']}
    src=Path(explicit) if explicit else next((ART/n for n in opts[which] if (ART/n).is_file()))
    im=Image.open(src).convert('RGB');w,h=im.size
    # Cutaway camera: choose a tight, low-contrast patch, not a complete scenic establishing frame.
    cr={'folded':(.12,.11,.95,.94),'receipt':(.03,.10,.86,.93),'strain':(.07,.07,.97,.97),'cover':(0,0,1,1)}[which]
    im=im.crop(tuple(round(v*(w if i%2==0 else h)) for i,v in enumerate(cr))).resize((W,H),Image.Resampling.LANCZOS)
    im=im.filter(ImageFilter.GaussianBlur({'folded':6.0,'receipt':7.0,'strain':3.2,'cover':1.8}[which]))
    im=ImageEnhance.Color(im).enhance(.91)
    ar=np.asarray(im,dtype=np.float32);yy,xx=np.ogrid[:H,:W];x=xx/W;y=yy/H
    # Keep the clay architecture luminous, push recesses towards chromatic shadow.
    lum=np.mean(ar,axis=2); sh=(1-lum/255)**1.4
    ar=ar*(.82+.05*np.exp(-((x-.56)/.45)**2-((y-.45)/.65)**2))[...,None]
    ar+=sh[...,None]*np.array([1,11,19]); tint=np.exp(-((x-.30)/.38)**2-((y-.31)/.48)**2)*.145
    ar+=(255-ar)*tint[...,None]*np.array([1,.65,.31])
    im=Image.fromarray(np.uint8(np.clip(ar,0,255)))
    return CinemaFrame(im,'street',vignette=.12,grain=.9,seed=2507).start(),src.name
@functools.lru_cache(maxsize=2)
def facemat(who):return C.painted_face(16 if who=='amin' else 3408)+C.cap(who=='amin')
def face(who,xlook=0,ylook=0,blink=0,stress=0,shock=0,skeptic=0,mouth=0):
    q=facemat(who)
    if who=='amin':
        eyes=[(-36,-15,27,35,-9),(35,-20,25,32,-5)]
        q+=P(f'M-78 {-48+stress*5} Q-63 {-65+shock*13-stress*6} -32 {-63-shock*15+stress*12} Q-17 {-64-shock*15+stress*10} -18 {-59-shock*15+stress*9} Q-48 {-55-shock*12+stress*7} -73 {-42+stress*5}Z','#492c27')+P(f'M9 {-60-shock*12+stress*8} Q30 {-76-shock*16} 62 {-65-shock*3-stress*6} L68 {-56-shock*3-stress*6} Q40 {-64-shock*12} 19 {-54-shock*10+stress*6}Z','#472a25')
    else:
        eyes=[(-40,-8,25,18,-8),(34,-17,23,16,-10)]
        q+=P(f'M-77 {-34-skeptic*16+stress*2} Q-53 {-42-skeptic*20} -15 {-43-skeptic*16+stress*10} L-18 {-31-skeptic*13+stress*10} Q-41 {-33-skeptic*10} -76 {-24-skeptic*15}Z','#422b26')
        q+=P(f'M7 {-40-skeptic+stress*10}Q39 {-58-skeptic*3} 65 {-63+stress*3}L71 {-53+stress*3}Q38 {-44} 17 {-30+stress*9}Z','#422b27')
    for i,(ex,ey,rx,ry,rot) in enumerate(eyes):
        ry=ry*(1-.30*stress+.18*shock);op=max(.012,1-blink)
        if op<.12:q+=P(f'M{ex-rx} {ey+3}q{rx} 9 {2*rx} -5','none',DARK,3.6)
        else:
            px=ex+rx*.48*xlook;py=ey+ry*.34*ylook
            bits=E(ex,ey,rx,ry,g('eye'),DARK,3.4,rotate=rot)
            bits+=E(px,py,6.4,9 if who=='hassan' else 11,'#352c29',rotate=rot)+E(px-2.2,py-3.0,1.8,2.5,'#fff4d6')
            q+=gr(bits,0,ey*(1-op),1,0,op)
        if stress>.3:q+=P(f'M{ex-rx-4} {ey+ry*.58}q-6 1 -9 -3','none','#9e6642',1.9)
    if who=='hassan':
        q+=P('M-16 24Q-3 12 6 16 16 10 30 17L19 26 8 25 2 30 -13 31Z','#4b3025',DARK,1.5)
    if shock>.35:
        q+=E(3,53,6+9*shock,3+6*shock,g('mouth'),DARK,2.3)
    elif stress>.16:
        h=8+13*stress
        q+=P(f'M-36 47 Q-9 {36+3*stress} 20 40 39 39 43 48 41 {46+h} 21 {46+h*.69} 3 {50+h*.64} -22 {54+h*.49} -39 61 -36 47Z',g('mouth'),DARK,2.8)
        q+=P('M-30 48Q-10 42 14 44 30 42 36 47 18 49 4 48L-27 54Z',g('eye'))
        q+=P('M-10 45l1 6M11 45l1 4','none','#b89a7a',1)
    elif mouth>.25:
        q+=P('M-33 47Q-13 60 16 49 27 44 34 41 27 65 5 69 -16 71 -33 47Z',g('mouth'),DARK,2.7)+P('M-27 50Q-2 60 28 46 19 56 3 59 -11 59 -27 53Z',g('eye'))
    else:
        q+=P(f'M-24 {48+skeptic*3} Q-1 {48+(1-skeptic)*11} 25 {47-skeptic*2}','none',DARK,3.2)+P('M-5 58q8 2 14 -1','none','#af7047',1.5)
    return q
def chest(who):
    if who=='amin':return C.body_amin()
    q=P(C.TORSO,g('orange'),DARK,4.3)+P('M39 96Q65 119 61 167L54 188Q65 133 31 113Z','#bd703b',op=.7)
    q+=P('M-53 120Q-59 130 -63 151','none','#ffd78b',2)+P('M-40 101Q-18 119 24 104','none','#b66635',3)
    return q
def bust(who,x,y,s,rot,hrot,**kw):
    return gr(chest(who)+gr(face(who,**kw),0,0,1,hrot),x,y,s,rot)
def arm(x,y,gx,gy,style='amin',bend=20):
    dx=gx-x;dy=gy-y;w=13 if style=='hassan' else 11
    q=C.limb(f'M{x} {y}Q{x+.33*dx} {y+.45*dy+bend} {x+.53*dx} {y+.6*dy+bend}T{gx} {gy}',w)
    # Cuff directly at wrist, rather than a floating sleeve.
    t=math.degrees(math.atan2(dy,dx));c= '#e39447' if style=='hassan' else '#ece3bd'
    q+=gr(P('M-19 -9Q-14 -11 -6 -8L0 -7 1 6 -8 9 -18 8Z',c,DARK,2.2)+P('M-13 -7l.5 14','none','#a7774a' if style=='hassan' else '#43827b',2.4),gx,gy,1,t)
    return q
def sleeve(x,y,gx,gy,who,near=False):
    # A broad, foreshortened coat-sleeve enters the foreground, following the
    # forearm all the way to the cuff. A mitten is inked separately over paper.
    dx=gx-x;dy=gy-y; dang=math.degrees(math.atan2(dy,dx));dist=math.hypot(dx,dy)
    width=30 if near else 17
    shape=f'M-45 {-width*1.44:.1f}C{.15*dist:.1f} {-width*1.27:.1f} {.50*dist:.1f} {-width*1.14:.1f} {dist-23:.1f} {-width*.47:.1f}L{dist-11:.1f} {width*.35:.1f} C{.64*dist:.1f} {width*.74:.1f} {.43*dist:.1f} {width*1.35:.1f} -45 {width*1.18:.1f}Z'
    q=P(shape,g('green' if who=='amin' else 'orange'),DARK,2.8)
    q+='<defs><clipPath id="sleevec"><path d="'+shape+'"/></clipPath></defs><g clip-path="url(#sleevec)">'
    if who=='amin':
        for j in [.08,.36,.62,.84]:
            a=j*dist;hi=1.8*width
            q+=P(f'M{a:.1f} {-hi:.1f}Q{a+18:.1f} 0 {a-2:.1f} {hi:.1f}','none','#e9deaf',max(7,25*(1-j)),.96)
    else:
        for j in [.13,.37,.51,.76]:
            a=j*dist; hi=(1-.6*j)*width
            q+=P(f'M{a:.1f} {-hi*.62:.1f}q16 6 24 6','none','#f7bd78',1.7,.61)
    q+=P(f'M-48 {width:.1f}Q{dist*.50:.1f} {width*1.12:.1f} {dist-10:.1f} {width*.1:.1f}L{dist} {width*2:.1f} -48 {width*2:.1f}Z','#76583d',op=.25)+'</g>'
    q+=P(f'M{dist-35:.1f} -8l20 -1 5 15 -22 4Z', '#e8d9b9' if who=='amin' else '#c97836',DARK,2.1)
    return gr(q,x,y,1,dang)
def paper_weather(seed=401):
    r=random.Random(seed);z=''
    for j in range(100):
        x=r.uniform(10,383);y=r.uniform(8,198)
        z+=P(f'M{x:.1f} {y:.1f}l{r.uniform(1.3,9.5):.1f} {r.uniform(-1.5,.1):.1f}','none',r.choice(['#9d754c','#fff3d7','#ab8b59']),r.uniform(.35,.68),r.uniform(.13,.42))
    return z
GRAIN=paper_weather()
def label_row(y,lab,num,sub,colour='#9e4035'):
    z=txt(23,y+17,lab,18,PETROL,700,spacing=1)
    z+=txt(24,y+30,sub,6.8,'#886d50',550,spacing=.62)
    z+=rect(218,y-5,145,67,'none',colour,2.8,6)+txt(291,y+47,str(num),54,colour,700,'middle',1.7,'DejaVu Serif')
    return z
def receipt_topsvg():
    z=P('M1 5Q36 1 71 3L389 1 394 8 391 195 384 201 6 202 0 197Z',g('paper'),'#735a42',2.4)
    z+=P('M3 7L387 4 388 193 381 197 9 198','none','#fff4ce',2.7)+P('M9 12L382 10 380 189 11 191Z','none','#b89d72',1.1)
    z+=GRAIN
    z+=rect(21,20,83,15,PETROL,rad=1)+txt(62,31,'MARRAKECH',8.8,'#fbdf9d',750,'middle',.7)
    z+=txt(113,31,'MOBILIER DU QUARTIER',10.8,PETROL,650,spacing=.55)
    z+=txt(21,67,'BON DE LIVRAISON',25.5,PETROL,750,spacing=-.2)+P('M21 77L370 75','none','#466665',1.7)
    z+=label_row(91,'COMMANDE','21','RÉF. DU MAGASIN')
    z+=P('M21 165L370 163','none','#a58c64',1)+txt(23,182,'PIÈCE : 1 CANAPÉ   •   LIVRAISON À DOMICILE',9.2,PETROL,650,spacing=.33)
    z+=P('M8 196Q81 194 149 195 269 198 386 191','none','#bc9766',1,.74)
    return z
def receipt_flap():
    z=P('M3 -1L391 -3 393 181 387 187 8 190 2 183Z',g('flap'),'#80684a',2.2)
    z+=P('M10 7Q135 5 268 7L383 5 384 176 12 180Z','none','#b59869',1.1)
    z+=gr(GRAIN,1,-1,1,0,.93)+rect(22,17,103,15,'#a95036',rad=1)+txt(74,28,'DESTINATION',8.9,'#fae2ab',700,'middle',1.1)
    z+=label_row(48,'PORTE','12','N° DE LA MAISON')
    z+=P('M21 139L370 136','none','#9e8760',1.05)+txt(21,159,'VÉRIFIER LE NUMÉRO AVANT DE DÉPOSER.',8.5,PETROL,650,spacing=.35)
    z+=P('M4 2Q120 6 216 1 332 -2 390 -1','none','#846846',3,.71)+P('M5 4Q114 9 216 4 326 0 387 2','none','#fff2c8',2,.8)
    return z
def trans(p,ox,oy,s,r):
    xx,yy=p;z=math.radians(r);return (ox+s*(xx*math.cos(z)-yy*math.sin(z)),oy+s*(xx*math.sin(z)+yy*math.cos(z)))
def fingers(gx,gy,flip=1,rot=-8,k=1):
    # Grip is layered as a palm underneath the sheet and a thumb on its face.
    z=P('M-44 24C-38 2 -31 -18 -20 -23 -12 -26 -8 -15 -13 -6 -4 -13 2 -23 12 -22 21 -19 16 -6 9 2 -2 17 -7 29 -23 33Z',g('mitten'),DARK,2.8)
    z+=P('M-29 1Q-15 -21 -12 -15M-21 13Q-8 0 3 -11','none','#d2995b',1.9,.82)
    return gr(z,gx,gy,k*flip,rot,k)
def thumb(gx,gy,rot=0,k=1):
    a=P('M-22 18C-17 1 -8 -15 2 -17 15 -22 21 -12 17 -4 8 7 -2 20 -9 24 -14 27 -22 23 -22 18Z',g('mitten'),DARK,2.7)+P('M-10 -1Q1 -19 12 -13','none','#d5a568',1.8)+P('M-10 14q6 -5 10 -3','none','#4c342b',1.45)
    return gr(a,gx,gy,k,rot)
def pointer(gx,gy,rot,sc=1):
    z=P('M-42 14C-33 7 -32 -9 -15 -14 -4 -17 0 -12 7 -15L46 -17C56 -17 58 -10 51 -7L14 1 14 8 5 14 -5 18 -22 22 -35 23Z',g('mitten'),DARK,2.6)
    z+=P('M9 -11Q25 -15 46 -14','none','#dba464',1.8)+P('M-22 5Q-13 -3 0 0M-17 11Q-9 4 4 6M-9 15Q-3 11 7 11','none','#493026',1.6)
    return gr(z,gx,gy,sc,rot)
TOP=receipt_topsvg(); FLAP=receipt_flap()
def receipt_scene(t,kind):
    unfold=kind=='receipt'; d=4 if unfold else 3
    look=sm(.28,.77,t)
    if unfold:
        lift=sm(.13,.61,t);openf=sm(.73,1.86,t);bounce=damp(t-1.86)
        scale=1.23+.05*lift;ang=-9+5*lift+3*openf+1.2*bounce
        ox=310+20*lift+10*openf;oy=202-35*lift-58*openf+2.5*bounce
        proj=math.sin(math.pi*.5*openf)+.035*bounce
        hx,hy=1052+17*sm(2.0,2.4,t),430-8*sm(2.0,2.5,t)
        eye=sm(1.55,2.02,t);side=sm(2.90,3.42,t);q=gr(C.limb('M58 118Q100 132 100 179L86 205',9)+C.fist(85,207,.96,0),hx,hy,1.56,-4)+bust('amin',hx,hy,1.56,-4,-4+8*eye,xlook=-.9+.65*side,ylook=.25+.69*eye-.62*side,blink=hump(2.72,2.89,t),shock=.93*eye-.35*side,mouth=.8*(1-eye))
        q+=gr(P('M82 -13q3 -8 3 -13 10 13 4 19 -5 3 -7 -6Z','#89c7c0','#777c66',1.1),hx,hy,1.49,-4) if t>2.05 else ''
    else:
        lift=sm(.12,.78,t);openf=0;proj=0
        scale=1.38; ang=-14+5*lift+1.9*hump(1.25,1.63,t);ox=298+34*lift;oy=279-70*lift+4*damp(t-.78)
        hx,hy=1083,425+8*sm(.74,1.02,t)
        q=gr(C.limb('M52 115Q100 135 91 169L69 198',10)+C.fist(70,200,.97,-8),hx,hy,1.62,5)+bust('hassan',hx,hy,1.62,5,-3-4*look,xlook=-.3-.63*look,ylook=.13+.52*look,blink=hump(1.98,2.19,t),skeptic=.2+.8*look)
    grip=trans((6,100),ox,oy,scale,ang)
    q+=sleeve(-44,grip[1]+93,grip[0]-9,grip[1]+12,'hassan' if unfold else 'amin',True)+fingers(*grip,rot=ang-26,k=1.38)
    if unfold:
        ex,ey=trans((365,198+187*max(0,proj)),ox,oy,scale,ang)
        grip2=(ex, ey-8+3*bounce);el=trans((-56,122),hx,hy,1.56,-4);q+=arm(*el,*grip2,'amin',31)+fingers(*grip2,flip=-1,rot=28+52*openf,k=1.17)
    # Tiny offset cast shadow on paper's underside. The back is only visible as
    # a dark folded lip until the hand swings it into the light.
    paper=P('M2 8L396 4 398 202 8 208 -1 201Z','#402f31',op=.35)+TOP
    if unfold and proj>.012:
        # Near edge bows out from hinge briefly. Face and its inscription project together.
        paper+=gr(FLAP,1,201,1,0,max(.012,proj))
        curl=.9*math.sin(math.pi*openf)
        paper+=gr(P('M3 0Q195 5 392 -2L393 21Q184 10 3 17Z','#7a5b42',op=.38*curl),1,201,1,0,max(.012,proj))
    else:
        paper+=P('M2 200Q90 199 176 201L389 197 387 204 31 209 4 207Z','#d8b581','#97764d',1.05)+P('M6 204L385 200','none','#fff0be',1.45)
    q+=gr(paper,ox,oy,scale,ang)+thumb(*grip,rot=ang+17,k=1.33)
    if unfold:q+=thumb(*grip2,rot=ang-95+37*openf,k=1.16)
    else:
        # Index finger enters, taps the prominent order number, then rests to
        # the left of it, so the viewer can read 21 well before the cut.
        tap=hump(1.18,1.54,t)+.56*hump(1.66,1.89,t)
        aim=trans((336+8*sm(1.85,2.36,t),143),ox,oy,scale,ang)
        enter=sm(.45,1.16,t)
        x=aim[0]+61+65*(1-enter)-9*tap;y=aim[1]+35+103*(1-enter)-11*tap
        sh=trans((-48,120),hx,hy,1.62,5)
        ex,ey=sh; endx,endy=x+24,y+10
        q+=C.limb(f'M{ex:.1f} {ey:.1f}Q{ex-63:.1f} {ey+16:.1f} {ex-77:.1f} {ey-22:.1f}Q{ex-99:.1f} {ey-80:.1f} {endx:.1f} {endy:.1f}',11)+gr(pointer(0,0,-24,1.05),x,y,-1,0,1)
    return q
def shoe(x,y,dir=1,angle=0):
    return gr(P('M-11 -11C-5 -14 8 -12 12 -5 23 -5 39 0 40 9 38 17 14 16 -8 14 -18 13 -18 1 -11 -11Z',g('mitten'),DARK,2.8)+P('M-15 8Q10 14 37 8','none','#bd9569',2),x,y,dir,angle,1)
def legs(who,brace=.5):
    z=''
    for sign in [-1,1]:
        x0=sign*30;endx=sign*(52+brace*28)+(5 if who=='amin' else -3);endy=240+(3 if sign>0 else 0)
        z+=C.limb(f'M{x0} 185Q{sign*(53+brace*24)} 206 {endx} {endy}',10)
        z+=shoe(endx,endy,dir=sign,angle=sign*4)
    return z
def braced(who,px,py,sc,lean,headlean,stress,blink,xlook,shock=0):
    xw=trans((-55 if who=='hassan' else 55,115),px,py,sc,lean)
    z=legs(who,stress)+chest(who)
    z+=gr(face(who,xlook=xlook,ylook=.47,blink=blink,stress=stress,shock=shock,skeptic=.3 if who=='hassan' else 0),0,2*stress,1,headlean)
    if stress>.50:
        # Pegged on the temple instead of floating free in the scene.
        zx=80 if who=='amin' else -86;zy=-4+15*stress
        z+=gr(P('M0 -7Q3 -1 4 3 2 10 -3 7 -7 5 -3 0Z','#acd8c9','#788e81',1.15)+P('M-1 -2l-1 4','none','#fff2c6',.8),zx,zy,1.1)
    return gr(z,px,py,sc,lean)
def griphand(x,y,scale,flip=1,rot=0):
    # Defined with a narrow open crescent under the curled fingers: the brass
    # grip still peeks through instead of reading as an unconnected fist.
    z=P('M-18 -7C-22 -17 -13 -24 -5 -20 1 -25 8 -22 11 -17 17 -19 23 -13 21 -6L15 8C13 15 2 17 -7 13 -20 10 -24 1 -18 -7Z',g('mitten'),DARK,2.7)
    z+=P('M-16 -11q0 -8 8 -8M-7 -7q1 -13 9 -12m-1 14q3 -12 10 -12m-1 13q3 -9 8 -10','none','#c4935d',1.9)
    z+=P('M-9 7Q0 11 8 4','none','#4b3229',2);return gr(z,x,y,scale*flip,rot,scale)
def ground(im,x,y,width,angle=0):
    d=Image.new('RGBA',im.size);dc=ImageDraw.Draw(d)
    xx=x*S;yy=y*S;ww=width*S
    dc.ellipse((xx-.47*ww,yy-12*S,xx+.51*ww,yy+25*S),fill=(40,39,47,63));im.alpha_composite(d.filter(ImageFilter.GaussianBlur(12*S)))
def sofastage(im,t,poster=False):
    import p3_props as hero
    if poster:
        # The sofa makes the strong rising diagonal. Both faces flank the
        # dominant silhouette; Souad's tiny onlooker pose supplies the counterpoint.
        xx,yy,ww,angle=660,611,745,-9
        A=(172,329,1.34,6,-1);B=(1113,292,1.34,-7,1)
        pressure=.89; blinkA=0;blinkB=0;xlA=.52;xlB=-.67;sh=.0
        sy=0.
    else:
        effort=sm(.30,.95,t)*(1-sm(2.17,2.62,t)); release=hump(2.19,2.80,t);slide=sm(.68,1.35,t)*(1-sm(2.16,2.65,t));recover=damp(t-2.29)
        pressure=.14+.79*effort+.12*release
        xx=642+12*slide-5*recover;yy=566-13*effort+8*recover;ww=676;angle=-2.5-3.2*slide+1.7*recover
        A=(220+15*effort,326+12*effort-6*release,1.29,-5+8*effort,2-8*effort);B=(1064-13*effort,310+10*effort-5*release,1.31,4-9*effort,-2+9*effort)
        blinkA=hump(.10,.29,t)+hump(2.4,2.62,t);blinkB=hump(1.42,1.63,t)+hump(2.61,2.8,t)
        xlA=.35+.52*sm(2.67,3.07,t);xlB=-.54-.34*sm(2.72,3.2,t);sh=.42*release
        sy=6*sm(.5,1.0,t)
    raw=hero.anchors3('sofa',(xx*S,yy*S),ww*S,angle=angle,yaw=-14 if poster else -9)
    ga=tuple(v/S for v in raw['grip_left']);gb=tuple(v/S for v in raw['grip_right'])
    # Chronological physical blocking: arm joins actual transformed grip, torso
    # occludes its shoulder, then prop is laid over arms and fingers re-overlaid.
    ea=trans((-48,120),*A[:3],A[3]);eb=trans((51,118),*B[:3],B[3])
    far=''
    # The far hands brace on the upward side of each armrest, not at the feet.
    gripA=(ga[0]+11,ga[1]-ww*.125);gripB=(gb[0]-13,gb[1]-ww*.118)
    eaa=trans((47,121),*A[:3],A[3]);ebb=trans((-49,121),*B[:3],B[3])
    far+=arm(*eaa,*gripA,'hassan',16)+arm(*ebb,*gripB,'amin',12)
    ground(im,635,638,ww)
    for figure in [A,B]:
        for side in [-1,1]:
            foot=trans((side*(52+pressure*28),248),*figure[:3],figure[3])
            ground(im,foot[0]-9,foot[1]-9,85)
    if poster:
        # Souad, already at the *correct* destination, is watching the ordeal.
        far=gr(C.souad(),573,198,.46,-4)+far
    far+=braced('hassan',*A,pressure,blinkA,xlA,sh)+braced('amin',*B,pressure*.69,blinkB,xlB,.88 if poster else sh)
    composite(im,far)
    hero.draw3(im,'sofa',(xx*S,yy*S),ww*S,angle=angle,yaw=-14 if poster else -9)
    near=arm(*ea,*ga,'hassan',32+sy)+arm(*eb,*gb,'amin',24+sy)
    near+=griphand(*ga,1.07,1,-16)+griphand(*gb,1.08,-1,19)
    composite(im,near);return im

def sample(kind,t,back):
    f=back.copy()
    if kind in ['receipt','folded']:return composite(f,receipt_scene(t,kind))
    if kind=='strain':return sofastage(f,t)
    return sofastage(f,t,True)
def title_finish(im):
    # Letterpress-style hand-set series slug only, so poster remains legible
    # at 160px. Story pose and wrong-doored furniture carry the joke, not copy.
    z=P('M50 52L232 48 235 87 53 91Z','#284b4a','#203d40',1.6)+txt(142,77,'H O U M A',19,'#ffe2a0',720,'middle',2)
    z+=P('M52 95l180 -4','none','#e2b572',1.6,.9)
    composite(im,z);return poster_finish(C._texture(ImageEnhance.Color(im.convert('RGB')).enhance(1.045),483),intensity=.74,focus=(.51,.48))
def run(kind,plate=None, preview=False):
    back,src=bg(kind,plate)
    if preview:
        t={'folded':1.8,'receipt':2.5,'strain':1.4,'cover':1.3}[kind]
        f=sample(kind,t,back);f=title_finish(f) if kind=='cover' else f.convert('RGB')
        path=ART/f'p3_cinema_{kind}_preview.jpg';f.resize((960,540),Image.Resampling.LANCZOS).save(path,quality=93);print(path,flush=True);return
    if kind=='cover':
        f=title_finish(sample(kind,1.4,back));f.save(ART/'p3_cinema_Free-Delivery-cover.jpg',quality=96,subsampling=0)
        f.resize((320,180),Image.Resampling.LANCZOS).save(ART/'p3_cinema_cover_320.png')
        print('Cover saved on',src,flush=True);return
    n={'folded':72,'receipt':96,'strain':96}[kind];video=ART/f'p3_cinema_{kind}_H.mp4'
    t0=time.perf_counter()
    ac=subprocess.Popen(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate','24','-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(video)],stdin=subprocess.PIPE)
    refs=[];sigs=[];moments={2,n//5,2*n//5,3*n//5,4*n//5,n-3};success=False
    try:
        for i in range(n):
            f=sample(kind,i/FPS,back).convert('RGB')
            if i in moments:refs.append(f.resize((384,216),Image.Resampling.LANCZOS))
            sigs.append(hashlib.sha256(f.resize((160,90),Image.Resampling.BILINEAR).tobytes()).hexdigest())
            ac.stdin.write(f.tobytes())
        success=True
    finally:
        if ac.stdin:ac.stdin.close()
        code=ac.wait()
    if not success or code:raise RuntimeError('encode failed')
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_read_frames','-of','json',str(video)]))['streams'][0]
    assert probe['nb_read_frames']==str(n) and probe['width']==W and probe['height']==H and probe['r_frame_rate']=='24/1'
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-threads','2','-i',str(video),'-f','null','-'],check=True)
    sheet=Image.new('RGB',(1152,432))
    for j,f in enumerate(refs):sheet.paste(f,(j%3*384,j//3*216))
    sheet.save(ART/f'p3_cinema_{kind}_proof.jpg',quality=94)
    rec={'shot':kind,'plate':src,'format':probe,'decode':'ffmpeg full decode: success','distinct_160px_frame_hashes':len(set(sigs)),'frames':n,'wall_seconds':round(time.perf_counter()-t0,2),'sha256':hashlib.sha256(video.read_bytes()).hexdigest()}
    (ART/f'p3_cinema_{kind}_check.json').write_text(json.dumps(rec,indent=2)+'\n')
    print(json.dumps(rec),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('shot',choices=['folded','receipt','strain','cover']);a.add_argument('--plate');a.add_argument('--preview',action='store_true');args=a.parse_args()
    run(args.shot,args.plate,args.preview)
