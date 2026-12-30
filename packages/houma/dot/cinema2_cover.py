"""Original illustrated title-free key art for Houma (Dot cover/thumbnail).

Not a film screenshot: the poster redraws the locked silhouettes in three
distinct poses, places the actual episode umbrella and etched tea glass in the
new cafe, then applies a fixed gouache stock. Original source SVG and approved
cast art are portable. The portable librsvg rasterizer lives in props2.
"""
from pathlib import Path
import argparse, sys, math, random
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
import numpy as np
from cinema2 import CinemaFrame,poster_finish
import props2 as props

import sys as _sys; _sys.path.insert(0,str(Path(__file__).resolve().parent))
import config as _config
ROOT=_config.art_dir().parent
W,H=1920,1080;S=1.5
def P(d,fill,st=None,sw=1,op=1):
    return f'<path d="{d}" fill="{fill}" stroke="{st or "none"}" stroke-width="{sw}" opacity="{op}" stroke-linecap="round" stroke-linejoin="round"/>'
def E(x,y,a,b,fill,st=None,sw=1,op=1,rotate=0):
    return f'<ellipse cx="{x}" cy="{y}" rx="{a}" ry="{b}" transform="rotate({rotate} {x} {y})" fill="{fill}" stroke="{st or "none"}" stroke-width="{sw}" opacity="{op}"/>'
def gradient(i,stops,kind='linear',attrs='x1="0%" x2="100%" y1="15%" y2="85%"'):
    name='radialGradient' if kind=='radial' else 'linearGradient'
    return f'<{name} id="{i}" {attrs}>'+''.join(f'<stop offset="{off}%" stop-color="{c}"/>' for off,c in stops)+f'</{name}>'
def g(k):return 'url(#'+k+')'
INK='#4a2a23';INKD='#38252b';LIGHT='#ffd88a'
HEAD='M-99 -28 C-93 -74 -61 -101 -17 -103 34 -109 74 -83 94 -40 111 -4 100 39 78 68 54 98 21 107 -19 102 -68 98 -99 70 -106 29 -110 6 -106 -13 -99 -28Z'
TORSO='M-41 90 C-59 107 -66 144 -65 166 -67 185 -56 197 -40 202 -14 209 27 207 50 194 63 184 65 169 58 142 52 119 41 99 32 89Z'
def defs():
    a=''
    for i,st in {
      'amber':[(0,'#fff1b6'),(23,'#ffc978'),(50,'#eda655'),(75,'#d77f3f'),(100,'#aa5833')],
      'skinSide':[(0,'#fff1bd'),(25,'#ffd27b'),(60,'#efac54'),(79,'#db8543'),(100,'#a65732')],
      'red':[(0,'#ff7d41'),(24,'#ef5236'),(56,'#c83232'),(79,'#96323c'),(100,'#623543')],
      'navy':[(0,'#74999a'),(25,'#496972'),(65,'#344654'),(93,'#283344'),(100,'#3f4450')],
      'scarf':[(0,'#fa7f88'),(26,'#df436f'),(58,'#b82d61'),(83,'#852b59'),(100,'#5c4258')],
      'white':[(0,'#fff9d1'),(45,'#f5e5b9'),(80,'#cbb186'),(100,'#89928c')],
      'green':[(0,'#65bbb1'),(33,'#398d88'),(69,'#286566'),(100,'#264748')],
      'orange':[(0,'#ffce75'),(26,'#f8a54b'),(56,'#e48938'),(79,'#bf6530'),(100,'#914c32')],
      'mustard':[(0,'#ffdd8d'),(35,'#edb94c'),(75,'#c58c35'),(100,'#7f6637')],
      'mitten':[(0,'#b57643'),(28,'#86552f'),(62,'#66402b'),(84,'#4b332b'),(100,'#392c2c')],
      'eye':[(0,'#fffce7'),(54,'#fff3d5'),(85,'#e1c8a7'),(100,'#a6a7a1')],
      'mouth':[(0,'#48231e'),(45,'#46221d'),(100,'#913731')],
      'wood':[(0,'#e2a164'),(25,'#a75e39'),(65,'#743f2b'),(100,'#4c3230')],
      'water':[(0,'#fff9c2'),(22,'#b5e5d6'),(50,'#73c3bd'),(75,'#3a858f'),(100,'#176276')],
    }.items():a+=gradient(i,st)
    a+=gradient('headlight',[(0,'#fff2ae'),(22,'#ffd682'),(52,'#f5b05b'),(72,'#e49a4d'),(88,'#c47c45'),(97,'#ac693e'),(100,'#a97047')],'radial','cx="24%" cy="28%" r="92%"')
    a+=gradient('headlight2',[(0,'#ffe6a0'),(30,'#efbe71'),(58,'#dfa455'),(82,'#be824a'),(96,'#a36943'),(100,'#8e694c')],'radial','cx="10%" cy="28%" r="98%"')
    a+='<clipPath id="faceclip">'+P(HEAD,'white')+'</clipPath><clipPath id="shirts">'+P(TORSO,'white')+'</clipPath>'
    return a
def painted_face(seed=34):
    q=P(HEAD,g('headlight' if seed==16 else 'headlight2'),INKD,4.5)
    q+='<g clip-path="url(#faceclip)">'
    q+=P('M-119 -12C-77 -89 -25 -109 52 -75 86 -58 101 -30 105 -11 94 -84 42 -125 -28 -123 -92 -121 -121 -86 -119 -12Z','#bf7945',op=.31)
    q+=P('M-97 -29C-67 -65 -13 -83 34 -76 67 -72 86 -49 98 -19L111 -33 98 -84 53 -116 -33 -128 -98 -83Z','#834d36',op=.18)
    q+=P('M47 87Q88 66 95 20 109 -12 104 -28L116 1 109 76 70 110Z','#648a8b',op=.26)
    q+=P('M-109 24C-104 72 -75 99 -36 106 14 116 70 103 94 62 109 38 114 1 104 -19 101 20 84 53 53 72 11 98 -56 95 -86 64Z','#9d593d',op=.33)
    q+=P('M71 -79C98 -42 94 -13 90 9 88 37 75 67 58 81 87 69 104 52 111 21 118 -26 103 -62 83 -90Z','#699397',op=.21)
    q+=P('M-103 6Q-104 -57 -42 -88 -75 -66 -90 -20Z','#ffe6a1',op=.60)
    rng=random.Random(seed)
    for j in range(112):
        x=rng.uniform(-105,100);y=rng.uniform(-102,104);lx=rng.uniform(5,20)
        q+=P('M%.1f %.1fq%.1f -3.2 %.1f -4.7'%(x,y,lx*.35,lx),'none',rng.choice(['#9d5f3e','#fff0ac','#ce7a42']),rng.uniform(.30,1.10),rng.uniform(.08,.25))
    q+='</g>'
    q+=P('M-102 -9Q-94 -64 -53 -85','none','#ffeab0',1.8,.80)
    q+=P('M88 46Q78 68 53 84','none','#9ea99a',1.1,.62)
    return q
def cap(red):
    if red:
        s=P('M-66 -75C-104 -78 -117 -73 -125 -65 -127 -61 -122 -58 -114 -58L-80 -63 -61 -67Z',g('red'),INKD,3.8)
        s+=P('M-110 -63Q-119 -64 -113 -68L-84 -74','none','#f88849',1.1)
        s+=P('M-78 -72C-86 -93 -82 -116 -68 -130 -52 -148 -21 -150 3 -136 18 -128 30 -111 32 -100L-61 -72Z',g('red'),INKD,4.)
        s+=P('M-72 -89Q-77 -129 -48 -136 -18 -148 6 -126','none','#ffad60',2.0,.77)
        s+=P('M-52 -139Q-31 -137 -25 -110','none','#942e31',1.7,.8)
        s+=P('M-37 -102Q-25 -116 -13 -111L-5 -101Z','#e5a45f','#583026',2)
        s+=P('M-76 -77C-49 -90 -12 -99 32 -102L30 -94C-7 -94 -43 -85 -73 -69Z','#a93334',INKD,2)
    else:
        s=P('M-69 -80C-71 -99 -64 -117 -49 -127 -33 -140 -7 -141 13 -137 32 -132 49 -118 52 -101L39 -87Z',g('navy'),INKD,4.0)
        s+=P('M-59 -106Q-45 -140 -11 -136','none','#9bb5ac',1.9,.9)
        s+=P('M-30 -137Q-8 -135 6 -111','none','#324b54',1.6)
        s+=P('M-77 -87C-42 -88 -17 -96 14 -105 35 -111 69 -119 91 -115 102 -114 105 -109 99 -104 93 -96 71 -92 50 -91 17 -89 -22 -80 -72 -77Z',g('navy'),INKD,3.8)
        s+=P('M45 -107Q78 -120 94 -111','none','#8dabb0',1.6,.7)
    return s
def brows_amin():
    return (P('M-77 -46Q-67 -65 -45 -72 -25 -80 -19 -73 -21 -67 -39 -62 -60 -56 -77 -46Z','#533023')
            +P('M10 -67Q29 -79 53 -70 64 -65 63 -60 45 -64 32 -63 18 -61 10 -67Z','#432923')
            +P('M-58 -60Q-39 -73 -24 -73','none','#b16d37',1.3,.7))
def eye(x,y,rx,ry,rot,pupx,pupy,size=7):
    ret=E(x,y,rx,ry,g('eye'),INKD,3.8,rotate=rot)
    ret+=P(f'M{x-rx*.97} {y-ry*.13} Q{x-rx*.81} {y-ry*.92} {x-rx*.15} {y-ry*.97}','none','#67392c',2.0,.78)
    ret+=E(x,y,rx-1.2,ry-1.1,'none','#f6dfad',.65,.68,rot)
    ret+=E(pupx,pupy,size,size*1.4,'#392b27',rotate=rot)
    ret+=E(pupx-1.2,pupy-3,size*.25,size*.31,'#fff4dd',op=.88)
    return ret
def body_amin():
    q=P(TORSO,g('white'),INKD,5.)
    q+='<g clip-path="url(#shirts)">'
    for i in (99,128,158,188):
        q+=P(f'M-80 {i-14}Q-22 {i+21} 67 {i-4}L71 {i+10}Q-11 {i+40} -83 {i+1}Z',g('green'))
        q+=P(f'M-69 {i-9}Q-51 {i+1} -40 {i+2}','none','#6baca0',1.3,.7)
    q+=P('M-66 97Q-64 196 -33 202L-81 202Z','#c4a16a',op=.38)+P('M42 86C42 123 62 154 30 208L79 207 78 89Z','#6d6862',op=.29)
    q+='</g>'
    q+=P('M-49 100Q-12 123 34 99','none','#2f5554',5)
    q+=P('M-61 130Q-67 145 -66 161','none','#bdefc5',1.7,.70)
    return q
def limb(pathd,w):
    return P(pathd,'none','#3b2a29',w+3)+P(pathd,'none',g('mitten'),w)+P(pathd,'none','#be8c56',max(.8,w*.115),.55)
def fist(x,y,sc=1,angle=0):
    s='<g transform="translate(%s,%s) rotate(%s) scale(%s)">'%(x,y,angle,sc)
    s+=P('M-12 6C-20 -4 -17 -19 -7 -21 0 -27 11 -21 14 -16 24 -15 24 -6 18 -1 14 1 14 8 7 13 1 18 -7 14 -12 6Z',g('mitten'),INKD,2.4)
    s+=P('M-13 -10Q-12 -23 -1 -20 10 -22 13 -14','none','#d09859',1.8)
    s+=P('M-7 -3Q-1 -10 9 -5M-6 4Q2 -2 11 2','none','#462f29',1.7)
    s+=P('M-14 1Q-14 7 -10 9','none','#aab3a2',1.2)
    return s+'</g>'
def amin():
    # Head and shoulders angled independently from the table, a new leaning
    # profile with pinched left hand, right elbow pressed against the umbrella.
    q=limb('M-39 192Q-51 208 -71 236',10)+limb('M35 194Q60 208 71 229',10)
    q+=limb('M-55 118Q-75 132 -98 133Q-110 124 -118 106',8)
    q+=fist(-120,101,.78,-30)
    q+=body_amin()
    q+=limb('M48 117Q66 136 83 140',9)
    q+='<g transform="translate(0,-2) rotate(-5)">'+painted_face(16)+cap(True)+brows_amin()
    q+=eye(-37,-15,28,41,-12,-25,-10,7.8)+eye(36,-22,26,37,-10,48,-17,7.3)
    # Wide angular open mouth, upper teeth and lower lip keyed to the eyebrows.
    q+=P('M-44 45C-37 25 -16 22 5 25 29 28 47 44 51 60 52 71 45 76 35 72 9 59 -12 71 -27 76 -44 82 -50 70 -44 45Z',g('mouth'),INKD,4)
    q+=P('M-36 42Q-15 26 5 31 21 32 35 43 23 42 8 43 -15 40 -36 49Z',g('eye'))
    q+=P('M-8 32L-9 41M14 33L16 42','none','#b79279',1.1)
    q+=P('M-24 71Q-7 60 11 61 23 61 35 68 7 65 -24 75Z','#d77958')
    q+=P('M-20 81Q-9 84 4 79','none','#bc7548',2,.65)
    q+=P('M-80 17Q-85 31 -84 35 -72 41 -72 32Z','#93cfc7','#776a53',1.7)
    q+=P('M-80 28l-1 4','none','#fff2bd',1.8)+P('M61 12q4 6 7 5M67 7q5 4 8 2','none','#cd874e',1.8,.85)
    return q+'</g>'
def hassan():
    q=limb('M-28 193Q-31 217 -29 244',10)+limb('M35 195Q49 220 46 241',10)
    q+=limb('M48 117Q82 131 83 157L75 176',9)+fist(74,181,.83,10)
    q+=P(TORSO,g('orange'),INKD,4.5)
    q+=P('M32 99Q53 112 54 143 46 126 28 124Z','#c67537',op=.75)
    q+=P('M-53 122Q-60 134 -62 146','none','#ffd988',2.3)
    q+=P('M26 176L40 170M30 181l17 -7','none','#a95f37',1.5,.68)
    q+=P('M-42 104Q-29 120 -3 118','none','#ae6939',2.7)
    # Cup-hand extended under the spill. Slim dark arms retained, cuff is orange.
    q+=limb('M-49 119Q-72 137 -96 144Q-111 141 -129 129',9)
    q+=P('M-60 117Q-56 128 -64 137L-76 132 -71 119Z',g('orange'),INKD,2.5)
    q+=fist(-134,126,.95,-64)
    cuff=P('M2 -7 Q12 -11 22 -6L25 5Q18 9 8 10L2 4Z',g('orange'),INKD,2.1)
    cuff+=P('M6 -6Q11 -2 11 6M11 -8Q16 -2 16 6M17 -6l4 8','none','#a55830',1.3)
    cuff+=P('M5 -7q9 -2 14 0','none','#ffe0a2',1.4,.92)
    q+=gr(cuff,-134,126,1.,18)
    q+='<g transform="rotate(8)">'+painted_face(3408)+cap(False)
    # Two sweeping black brows, proud face registering the sagging damp cuff.
    q+=P('M-79 -30Q-60 -38 -33 -46L-12 -50 -20 -34Q-52 -27 -76 -20Z','#3c2924')
    q+=P('M7 -33L22 -42Q50 -61 71 -65L76 -53Q49 -48 21 -30Z','#422b24')
    q+=P('M-69 -29L-32 -39M29 -41Q50 -54 65 -58','none','#905934',1.8,.83)
    q+=P('M-71 -15Q-58 16 -30 12 -14 10 -12 -4L-13 -16Q-43 -12 -71 -15Z',g('eye'),INKD,3)
    q+=E(-49,0,5.7,11,'#342824',rotate=6)+E(-51,-4,1.8,2.9,'#fff3d2')
    q+=P('M12 -15Q14 7 33 6 57 4 64 -22 37 -16 12 -15Z',g('eye'),INKD,3)
    q+=E(25,-6,5.8,10,'#3d2c27',rotate=12)+E(23,-10,1.8,2.9,'#fff0c7')
    # Signature small central moustache, distinct from the inclined mouth.
    q+=P('M-14 25Q-1 14 8 17 17 12 29 17L18 27 8 26 2 31 -13 32Z','#492f24',INKD,1.6)
    q+=P('M-9 45Q16 37 36 49 19 43 11 48 -2 49 -9 45Z','#4a3025')
    q+=P('M-8 52Q8 54 18 51','none','#c27e4c',1.2)
    q+=P('M-77 7q5 8 10 8m-9 0q5 6 11 7','none','#ce8b58',1.3)
    return q+'</g>'
def souad():
    q=limb('M-27 194L-40 244',8)+limb('M25 195L30 246',8)
    q+=P('M-40 239q-6 1 -11 7 -3 5 14 3l6 -3 -3 -7Z',g('mitten'),INKD,2.3)+P('M26 240q6 0 12 4 16 8 -5 7l-10 -4Z',g('mitten'),INKD,2.3)
    q+=P(TORSO,g('mustard'),INKD,4)
    q+=P('M-80 -93C-52 -133 13 -141 59 -112 95 -89 109 -45 105 5 106 51 86 77 71 101L38 105 16 135C-7 116 -57 96 -78 76 -126 36 -127 -30 -80 -93Z',g('scarf'),INKD,4.)
    q+=P('M-99 -51Q-67 -122 -7 -122 56 -121 77 -77','none','#f58490',2)
    q+=P('M-85 41Q-51 88 18 107L42 96','none','#8f3159',3.)
    q+='<g transform="translate(-1,-2) scale(.85,.88)">'+painted_face(68)
    q+=P('M-90 -52Q-52 -100 14 -96 71 -94 90 -58 70 -93 41 -106 -37 -124 -85 -79Z','#a53460',INKD,3)
    q+=P('M-72 -25Q-48 -34 -18 -39','none',INKD,4)+P('M12 -42Q39 -36 66 -44','none',INKD,4)
    q+=P('M-75 -13Q-65 16 -41 16 -22 13 -15 -18Z',g('eye'),INKD,3)
    q+=E(-39,-2,5,10,'#483029')+P('M13 -23Q13 7 35 6 56 4 66 -27Z',g('eye'),INKD,3)+E(40,-12,6,10,'#483029')
    q+=P('M-12 51Q7 47 21 52','none',INKD,2.6)+'</g>'
    q+=limb('M-54 121Q-49 153 -20 148L28 132',7)+limb('M51 122Q51 149 24 149L-20 142',7)
    q+=fist(-23,141,.70,24)+fist(26,133,.65,-54)
    return q
def title_art():
    return f'<defs>{defs()}</defs>'
def gr(content,x,y,sc,rot=0):return f'<g transform="translate({x},{y}) rotate({rot}) scale({sc})">'+content+'</g>'
def svg_image(content,save=None):
    art=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 1280 720">'+title_art()+content+'</svg>'
    if save:Path(save).write_text(art)
    return props._convert(art.encode(),W,H)
def composite(dst,svg,save=None):
    dst.alpha_composite(svg_image(svg,save))
def _texture(im,seed=22):
    # Pigment broken up on the same paper, including the faces, but *in* the
    # painted layers instead of opaque white dust over the finished image.
    c=np.asarray(im.convert('RGB'),dtype=np.float32).copy();h,w=c.shape[:2]
    r=np.random.default_rng(seed)
    def f(hs,ws):
        ar=np.uint8(np.clip(127+r.normal(0,31,(hs,ws)),0,255))
        return (np.asarray(Image.fromarray(ar).resize((w,h),Image.Resampling.BICUBIC),np.float32)-127)/31
    y,x=np.ogrid[:h,:w]; brus=f(max(8,h//14),max(8,w//37))*.99+f(h//3,w//8)*.85+f(h//40,w//12)*.80
    c+=brus[:,:,None]*np.array([1.9,1.6,1.4])
    return Image.fromarray(np.uint8(np.clip(c,0,255)))
def _bg(plate):
    p=Image.open(plate).convert('RGB').resize((W,H),Image.Resampling.LANCZOS)
    # Stronger pictorial art direction: retain actual café detailing, blur only
    # by optical plane, high-value strip to reflect from tea and sleeve.
    p=p.filter(ImageFilter.GaussianBlur(2.0))
    ar=np.asarray(p,dtype=np.float32);lum=.30*ar[:,:,0]+.59*ar[:,:,1]+.11*ar[:,:,2]
    shade=(1-lum/255)**1.6; y,x=np.ogrid[:H,:W];nx=x/W;ny=y/H
    glow=np.exp(-(((nx-.37)/.28)**2+((ny-.39)/.39)**2)*2.0)
    ar*=np.stack([.85+0*lum,.815+0*lum,.79+0*lum],axis=-1)
    ar+=shade[...,None]*np.array([0,9,13]);cool=.09+.18*np.clip((nx-.50)/.45,0,1);ar=ar*(1-cool[...,None]*shade[...,None])+np.array([17,48,59])*cool[...,None]*shade[...,None];ar+=(255.-ar)*glow[...,None]*np.array([.14,.065,.010])
    # Art-directed projection through the café's window bars. The narrow
    # diagonal breaks up the large blank sand wall behind the bead, with
    # softened rays local to the plaster, rather than a white filter on faces.
    wall=(np.clip((ny-.27)*10,0,1)*np.clip((.67-ny)*9,0,1)
          *np.clip((nx-.25)*9,0,1)*np.clip((.76-nx)*12,0,1))
    barpos=nx-.61*(ny-.37)
    bounce=np.zeros((H,W),np.float32)
    for ctr,wgt in ((.345,.33),(.395,.62),(.444,.7),(.496,.47),(.543,.20)):
        bounce+=wgt*np.exp(-((barpos-ctr)/.020)**4)
    bounce*=wall*.115
    ar+=(255.-ar)*bounce[...,None]*np.array([1.,.64,.25])
    return Image.fromarray(np.uint8(np.clip(ar,0,255))).convert('RGBA')
def make(plate,finaldir):
    out=Path(finaldir);out.mkdir(parents=True,exist_ok=True);frame=_bg(plate)
    # Crooked framed print/high shutters add a dark vertical at far left.
    # Stage background character smaller and out of the frontal high-value band.
    far=svg_image(gr(souad(),105,420,.68,-3))
    feet=[((105+(-40*.9986+244*.0523)*.68)*S,(420+(-40*(-.0523)+244*.9986)*.68)*S),
        ((105+(30*.9986+246*.0523)*.68)*S,(420+(30*(-.0523)+246*.9986)*.68)*S)]
    # Only Souad's feet are visible beyond the foreground table; her shadow is
    # projected from that real silhouette, with two correct foot contacts.
    CinemaFrame(frame,grade=0,grain=0,vignette=0).shadow(frame,far,(0,0),feet,.88)
    far=far.filter(ImageFilter.GaussianBlur(.60));frame.alpha_composite(far)
    # Layered umbrella: original prop from the episode, artist-pinned hand.
    base=(493*S,550*S); width=700*S; tilt=4.
    props.draw_prop(frame,'umbrella',base,width,open_frac=1.,tilt=tilt)
    # Same real body materials, shape-specific original *poster* drawing, not
    # animated scene sprites. Asymmetric age/personality specific silhouettes.
    pose1=gr(amin(),351,385,1.50,-5)
    pose2=gr(hassan(),1034,382,1.48,6)
    composite(frame,pose1+pose2,out/'cinema2_cover_drawing.svg')
    # The foreground canopy shaft escapes along Amin's shoulder. Define correct
    # link/meet in world coordinates from real umbrella anchor then stamp hand.
    a=props.anchors('umbrella',base,width,open_frac=1,tilt=tilt)
    gx,gy=np.asarray(a['grip'])/S
    # Forearm travels from mapped right elbow (not under the head) to real shaft.
    # Clip behind inked gripping palm. Both painted cuffs remain unobstructed.
    def pt(x,y):
        z=math.radians(-5);return 351+1.5*(x*math.cos(z)-y*math.sin(z)),385+1.5*(x*math.sin(z)+y*math.cos(z))
    ex,ey=pt(83,140);wx,wy=pt(119,106)
    # The originally drawn outer forearm is only used if the shaft lands there.
    # Gear is re-inked from elbow to grip so the hand actually wraps brass.
    limbart=limb(f'M{ex:.1f} {ey:.1f}Q{(ex+gx)*.5:.1f} {ey-8:.1f} {gx:.1f} {gy:.1f}',13.0)
    composite(frame,limbart+fist(gx,gy,1.18,-9))
    # Table front, polished silver tray, then tiny protected glass. Foreground
    # is split so the glass bottom visibly meets its own reflected halo.
    table=P('M0 666Q370 619 770 644L1280 702 1280 720 0 720Z',g('wood'),'#573929',3)
    table+=P('M0 669C272 635 600 629 765 646L1278 702','none','#eab883',2.7)
    rng=random.Random(94)
    for i in range(70):
        yy=rng.uniform(664,725);x=rng.uniform(-40,1250);table+=P(f'M{x:.1f} {yy:.1f}q{rng.uniform(30,145):.1f} -6 160 -3','none',rng.choice(['#bf825c','#3f3431','#deaa72']),rng.uniform(.45,1.2),rng.uniform(.09,.29))
    composite(frame,table);props.draw_prop(frame,'tray',(606*S,690*S),350*S)
    props.draw_prop(frame,'glass',(603*S,665*S),118*S,fill=.63)
    # End drop: same end point as angled canopy right rim; one fat bright
    # droplet leads to Hassan's raised hand. Few thin capillary trails at rim.
    rx,ry=np.asarray(a['right_rim'])/S
    drx,dry=rx+1,ry+141
    wet=P(f'M{rx:.1f} {ry:.1f}q3.5 9 1.4 22','none','#bcd9c9',3.0,.90)
    wet+=P(f'M{rx+2:.1f} {ry+31:.1f}l.7 13','none','#bcddce',2,.65)
    wet+=E(rx+1,ry+67,2.0,4.4,'#a6e3da',op=.83)
    wet+=gr(P('M1 -27C4 -13 16 -3 14 8 12 20 -5 23 -12 12 -20 1 -5 -10 1 -27Z',g('water'),'#335d65',2.3)+P('M0 -14C0 -4 -10 -1 -9 9','none','#f4ffdd',3.2)+P('M-4 17Q4 20 9 14','none','#c4e8d3',1.45),drx,dry,1.19)
    # One tiny follow-bead, not a spray pattern. No reveal of Taher's plant.
    wet+=E(drx,dry-51,3.5,7.8,'#abd5ca','#467e7d',1.25)
    # Shallow arcs of the *previous* drop breaking on the forearm.
    wet+=P('M848 559q7 -9 11 -12 -3 8 -8 15M846 560q-7 -11 -12 -12 4 7 8 13','none','#badbc7',2.3,.86)
    wet+=E(863,545,1.75,3.3,'#d4e8d1',op=.85,rotate=25)+E(832,544,1.7,3.1,'#99bfc2',op=.72,rotate=-35)
    composite(frame,wet)
    # Print stock for the red hat, petrol canopy and brass. Do this after
    # materials are built and before granular paper/local contrast.
    frame=ImageEnhance.Color(frame.convert('RGB')).enhance(1.105)
    frame=poster_finish(_texture(frame),intensity=.92,focus=(.52,.49))
    frame.save(out/'cinema2_cover.jpg',quality=96,subsampling=0)
    frame.resize((320,180),Image.Resampling.LANCZOS).save(out/'cinema2_cover_320.png')
    # Actual reduced previews, including contrast at exploratory mobile sizes.
    sm=Image.new('RGB',(960,212),'#f2e9d7');s1=frame.resize((320,180),Image.Resampling.LANCZOS);s2=frame.resize((160,90),Image.Resampling.LANCZOS)
    sm.paste(s1,(0,0));sm.paste(s1.convert('L'),(320,0));sm.paste(s2,(640,0));sm.paste(s2.convert('L'),(800,0))
    ImageDraw.Draw(sm).text((8,190),'Houma cover  /  poster readability at 320px and 160px; color and neutral value',fill='#45382e')
    sm.save(out/'cinema2_cover_mobile.jpg',quality=94)
    return out/'cinema2_cover.jpg'
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--plate',type=Path,default=ROOT/'art/cafe_wide.png');ap.add_argument('--out',type=Path,default=ROOT/'art');args=ap.parse_args();p=make(args.plate,args.out);print(p)
