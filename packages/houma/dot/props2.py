"""Hand-authored portable prop department for Houma: *Just One Drop*.

All positions are real screen pixels. `base_xy` is the authored bottom-centre
pivot, not an unstable alpha bounding box. `width` is the published design width
(the umbrella's OPEN width remains constant as the canopy folds). Tilt turns
clockwise on screen, around base_xy; flip mirrors BEFORE tilt. All anchors use
exactly the sprite transform, and can be used for real actor/prop contact.
Canonical SVG art is drawn locally. Compositing always preserves transparency.
No audio, network, or external assets used. Pillow plus system librsvg/cairo;
portable fallback: pre-baked PNGs in $HOUMA_ASSETS/art/props2-atlas or Inkscape CLI.
"""
from __future__ import annotations
from functools import lru_cache
from pathlib import Path
import ctypes as C, ctypes.util as CU, io, math, random, sys, shutil, subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageChops

HERE=Path(__file__).resolve().parent
import sys as _sys; _sys.path.insert(0,str(HERE))
import config as _config
ATLAS=_config.art_dir()/'props2-atlas'
SPECS={'glass':(168,222,84,213),'tray':(360,102,180,91),
       'basin':(316,204,158,194),'umbrella':(460,350,230,338),
       'can':(340,226,170,216),'plant':(236,288,118,276),'table':(348,298,174,285),'waterglass':(168,222,84,213),'saucer':(190,48,95,43)}

def _cl(x,a=0.,b=1.):return max(a,min(b,float(x)))
def _lerp(a,b,t):return a+(b-a)*t
def _pt(x,y):return f'{x:.2f} {y:.2f}'
def _attr(s):return s

def path(d,fill,stroke='none',sw=1,**kw):
    ex=' '.join(f'{k.replace("_","-")}="{v}"' for k,v in kw.items())
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}" stroke-linecap="round" stroke-linejoin="round" {ex}/>'
def ell(x,y,rx,ry,fill,stroke='none',sw=1,**kw):
    ex=' '.join(f'{k.replace("_","-")}="{v}"' for k,v in kw.items())
    return f'<ellipse cx="{x:.2f}" cy="{y:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:g}" {ex}/>'
def _grad(k,stops,vertical=False):
    out=f'<linearGradient id="{k}" x1="0%" y1="0%" x2="{0 if vertical else 100}%" y2="{100 if vertical else 0}%">'
    for p,c,*a in stops:out+=f'<stop offset="{p}%" stop-color="{c}" stop-opacity="{a[0] if a else 1}"/>'
    return out+'</linearGradient>'
def paint(k):return 'url(#'+k+')'
DEFS=''.join([
 _grad('metal',[(0,'#343234'),(6,'#555257'),(15,'#bfa18a'),(22,'#efc7a0'),(30,'#9b8e86'),(40,'#596b70'),(56,'#354d56'),(63,'#829b99'),(69,'#c6ccc0'),(78,'#687e81'),(89,'#3a5a64'),(97,'#30434d'),(100,'#55615d')]),
 _grad('edge',[(0,'#958472'),(12,'#ffdcaa'),(31,'#d6b28a'),(49,'#677779'),(72,'#c7dbcb'),(93,'#658b8e'),(100,'#344e58')]),
 _grad('brass',[(0,'#473d39'),(9,'#a87342'),(22,'#f9cf84'),(34,'#ba814b'),(50,'#745837'),(65,'#947c51'),(78,'#d4ae69'),(89,'#9b854f'),(100,'#524d39')]),
 _grad('cerm',[(0,'#0e424e'),(12,'#316767'),(25,'#5a9084'),(39,'#397774'),(60,'#175a62'),(75,'#104353'),(88,'#183540'),(100,'#394d4f')]),
 _grad('inner',[(0,'#223940'),(21,'#48606a'),(50,'#203941'),(83,'#142e36'),(100,'#668786')]),
 _grad('water',[(0,'#3b6469'),(23,'#688986'),(53,'#375f6b'),(75,'#456b75'),(100,'#91afa5')]),
 _grad('glass',[(0,'#afd5c7',.60),(6,'#e2ddbc',.88),(12,'#f7d7a2',.37),(26,'#c6d5bd',.11),(50,'#a6c7c1',.08),(71,'#749893',.22),(87,'#405f64',.52),(96,'#c6e0d3',.65),(100,'#365961',.75)]),
 _grad('tea',[(0,'#a14b24',.86),(10,'#ec9d49',.82),(27,'#af622b',.85),(56,'#79371f',.93),(85,'#603026',.92),(100,'#a26032',.88)]),
 _grad('wood',[(0,'#453b37'),(20,'#a77445'),(40,'#d2a46a'),(63,'#895e40'),(90,'#523d32'),(100,'#634c36')]),
 _grad('terra',[(0,'#9f5840'),(11,'#d28c5f'),(29,'#d69466'),(53,'#b36d4f'),(78,'#8c5748'),(94,'#654a44'),(100,'#76564b')]),
 _grad('leaf',[(0,'#1c5454'),(32,'#548569'),(53,'#899963'),(68,'#507d63'),(100,'#315e56')]),
 _grad('canopyA',[(0,'#286466'),(31,'#477e76'),(58,'#317372'),(86,'#215d66'),(100,'#194953')]),
 _grad('canopyB',[(0,'#193e49'),(39,'#2d5864'),(66,'#2b5261'),(100,'#203e4c')]),
 _grad('canopyC',[(0,'#823e38'),(30,'#bb6452'),(57,'#c77b60'),(78,'#a65c4d'),(100,'#663e3b')]),
 _grad('canopyD',[(0,'#375f68'),(24,'#577d78'),(57,'#376b70'),(91,'#27545e'),(100,'#27474e')]),
])

def _engrave_band(x0,x1,y,h, count, pale='#ecd399', shadow='#95633f'):
    dx=(x1-x0)/count; out=[]
    for i in range(count):
        x=x0+(i+.5)*dx
        out.append(path(f'M{x-dx*.47:.2f} {y:.2f} Q{x-dx*.15:.2f} {y+h*.35:.2f} {x:.2f} {y+h:.2f} Q{x+dx*.15:.2f} {y+h*.35:.2f} {x+dx*.47:.2f} {y:.2f} Q{x:.2f} {y-h*.56:.2f} {x-dx*.47:.2f} {y:.2f}Z','none',shadow,1.9,opacity='.8'))
        out.append(path(f'M{x-dx*.43:.2f} {y-.8:.2f} Q{x-dx*.12:.2f} {y+h*.23:.2f} {x:.2f} {y+h-.8:.2f} Q{x+dx*.1:.2f} {y+h*.25:.2f} {x+dx*.43:.2f} {y-.8:.2f}','none',pale,1.1,opacity='.85'))
        out.append(ell(x,y+1.4,1.2,1,'#c8a56d'))
    return ''.join(out)

def _brush(seed,box,n=110,color='#e8d3a5',opacity=.14,w=.65):
    rng=random.Random(seed); out=[];x0,y0,x1,y1=box
    for _ in range(n):
        x=rng.uniform(x0,x1); y=rng.uniform(y0,y1); l=rng.uniform(1,6);dy=rng.uniform(-.4,.8)
        out.append(path('M'+_pt(x,y)+'q'+_pt(l*.52,dy-.35)+' '+_pt(l,dy),'none',color,w,opacity=f'{rng.uniform(opacity*.23,opacity):.2f}'))
    return ''.join(out)

def _glass(o,f,water=False):
    shape='M24 27 C23 17 145 17 144 27 L130 192 Q129 207 114 210 Q83 218 52 209 Q40 206 39 192Z'
    y=_lerp(186,48,f); rx=_lerp(41,54,f); d=f'M{84-rx:.2f} {y:.2f} Q84 {y-10:.2f} {84+rx:.2f} {y:.2f} L128 190 Q126 204 109 205 Q82 212 56 205 Q43 202 42 190Z'
    out='<defs><clipPath id="gv"><path d="'+shape+'"/></clipPath></defs>'
    out+=path(shape,paint('glass'),'#425153',3)+ell(84,25,59.5,11,'#759798','#a4a99a',1.9,fill_opacity='.30')+ell(84,25,54,7,'none','#546c70',1.7)
    out+='<g clip-path="url(#gv)">'
    if f>.025:
        if water:
            out+=path(d,paint('water'),opacity='.34')+ell(84,y,rx,6.3,'#9ebdc1','#688e96',1.25,fill_opacity='.33')+path(f'M{84-rx+5:.1f} {y:.2f}q17 -5 36 -3.5','none','#e2eee1',1.6)
        else:
            out+=path(d,paint('tea'))+ell(84,y,rx,7.2,'#a16c36','#926137',1.3)+path(f'M{84-rx+4:.1f} {y:.2f}q16 -6 39 -4','none','#efb667',1.6)
    # Layered foot gives a true transparent glass heel rather than a paper cone.
    out+=path('M37 184 Q80 198 132 182 L132 203 Q85 223 37 202Z','#afc6bd','none',1,opacity='.35')
    for x,k in [(33,1),(44,.64),(123,.5),(138,.70)]:out+=path(f'M{x} 38 Q{x+1} 100 {x+(-10 if x>85 else 9)} 184','none','#f1dfb8',1.8,opacity=f'{k*.60:.2f}')
    # Artisanal tea-glass motif, contours curve around the wall.
    for yy,span,col,sw in [(51,56,'#9c794c',2.4),(53,56,'#f7d591',1.3),(72,55,'#bf9253',2.2),(74,55,'#f3ce86',1.1)]:
        out+=path(f'M{84-span} {yy}Q84 {yy+12} {84+span} {yy}','none',col,sw)
    for i in range(10):
        x=31+11.7*i; bend=5*(1-((x-84)/56)**2); yy=59+bend
        out+=path(f'M{x-5:.1f} {yy:.1f}q3 -3.8 5 -6 q2 3 5 6 q-3 2.6 -5 6 q-2 -3.4 -5 -6Z','none','#d8b06b',1.5)+ell(x,yy,1.3,1.4,'#f3d28c')
    for x in [48,67,89,110]:out+=path(f'M{x} 123q-2.3 12 0 23','none','#fbdca9',.85,opacity='.20')
    out+='</g>'+path('M25 25 C27 12 143 12 144 25 C145 39 27 40 25 25Z','none','#b1c5b7',2.1)+path('M27 22Q41 14 64 16','none','#ffebbd',2.5)+path('M42 191Q43 205 55 205','none','#f3e0b5',2.4)
    return out

def _tray(o,f):
    out=path('M7 48 Q12 17 173 11 Q329 9 352 45 Q356 56 345 65 Q317 87 189 93 Q48 93 14 68 Q5 62 7 48Z',paint('brass'),'#493d37',3.3)
    out+=ell(180,45,171,32,'#9d8353','#f1cc8a',2.6)+ell(180,46,160,27,paint('brass'),'#705e46',2)+ell(180,46,139,20,paint('edge'),'#c8a370',1.9)+ell(180,47,126,16,paint('brass'),'#9c865c',1)
    for r in [31,54,75,98]:out+=ell(180,47,r,r*.122,'none','#cbb37b',.9,opacity='.8')
    for i in range(24):
        a=math.radians(i*15); x=180+math.cos(a)*149; y=45+math.sin(a)*23; out+=ell(x,y,2.5,1.1,'#e5c281')
    out+=path('M16 63 C78 96 282 97 343 65','none','#70533d',3)+path('M24 65 C53 76 106 84 149 84','none','#ffe4a8',1.8)
    return out

def _basin(o,f):
    wall='M19 73 Q13 54 28 52 L289 49 Q305 52 300 77 L274 156 Q269 180 246 185 Q158 206 68 183 Q46 177 41 157Z'
    out='<defs><clipPath id="bw"><path d="'+wall+'"/></clipPath></defs>'
    # Wire handle hangs behind the rim, visibly attached by brass rivets.
    out+=path('M37 92 C50 -12 261 -19 279 89','none','#303e43',6.4)+path('M39 88 C53 -10 258 -16 277 86','none',paint('edge'),3.6)
    out+=path('M117 19 Q151 6 186 15','none','#614936',9)+path('M119 17 Q150 6 184 13','none','#c29561',5)+path('M123 14 Q147 8 169 10','none','#e5b979',1.2)
    out+=path(wall,paint('metal'),'#2b373f',3.2)+f'<g clip-path="url(#bw)">'+_brush(501,(26,77,295,179),235)+'<g opacity=".72">'
    for i in range(17):
        x=32+15*i; bend=(158-x)*.10
        out+=path(f'M{x} 77 q{bend:.2f} 48 {1.9*bend:.2f} 97','none','#d0c8b3',.85)+path(f'M{x+2} 77 q{bend:.2f} 48 {1.9*bend:.2f} 97','none','#53636a',.9)
    out+='</g>'+path('M39 133Q154 163 283 131','none','#3d4e55',2.7)+path('M39 135Q154 166 283 133','none','#b3b8aa',1.35)+path('M40 148Q153 180 280 146','none','#4a5960',2.5)+path('M40 151Q153 183 280 149','none','#aeaba0',1.3)+'</g>'
    out+=ell(158,63.5,142,30.2,paint('inner'),'#3e494b',3.5)
    if f>0.01:
        # The front lip occludes most of a low waterline; a full basin exposes
        # a much wider surface. The metal cavity remains visible behind it.
        wy=_lerp(77.5,63.3,f);wrx=_lerp(101,139,f);wry=_lerp(8.5,23.5,f)
        out+=ell(158,wy,wrx,wry,paint('water'),'#324d56',1.3)+path(f'M{158-wrx*.76:.1f} {wy+1:.1f}q26 -5 49 -5m52 5q34 -4 50 -3','none','#acc3b3',1.35,opacity='.62')
    out+=ell(158,62,144,30.5,'none',paint('edge'),5.4)+path('M22 57 C39 38 91 32 139 32','none','#ffe0ad',2)+path('M24 70 C75 102 230 100 286 75','none','#a7b9ad',1.9)
    for x in [35,280]:out+=ell(x,85,4.8,5.3,'#697473','#334a53',1.5)+ell(x-1,83,1.7,1.4,'#e9c28f')
    out+=path('M62 180 Q154 205 255 181','none','#5d6261',3.4)+path('M79 184Q118 193 144 192','none','#d1c9ae',1.4)
    return out

def _umbrella_geom(o):
    # Shaft and hub stay put. As the runner climbs the pole, cloth rises and
    # spreads along bowed ribs; there is no nonphysical whole-sprite scale.
    u=_cl(o); opening=math.sin(u*math.pi/2); half=24+196*opening; apex=(230,20.); ends=[]
    for k,drop in zip([-1,-.68,-.25,.21,.66,1],[2,15,27,28,17,1]):
        ends.append((230+k*half, _lerp(258 if abs(k)>.7 else 267,120+drop,opening)))
    return half,apex,ends

def _umbrella(o,f):
    half,(x0,y0),ends=_umbrella_geom(o);u=math.sin(_cl(o)*math.pi/2)
    out=path('M230 21V303','none','#253d44',7)+path('M228.7 18V302','none','#bba98b',2.2)
    out+=path('M230 292 L230 313 C230 342 192 345 187 318 Q186 312 189 310','none','#3b302d',11)+path('M230 294L230 313C230 339 193 341 190 316','none',paint('wood'),7)+path('M227 318q-4 15 -18 15','none','#dda977',1.6)
    run=_lerp(242,85,u)
    for xx,yy in ends:
        lx=_lerp(x0,xx,.60); ly=_lerp(y0,yy,.62)-10*u
        out+=path('M'+_pt(230,run)+'L'+_pt(lx,ly)+'L'+_pt(xx,yy),'none','#4e4c48',2.4)
    out+=path(f'M227 {run}h6v12h-6Z','#6c7976','#34474c',1.5)
    def rib(e,reverse=False):
        x,y=e;dx=x-x0;dy=y-y0
        # Crown tangent leaves apex horizontally; the upper dome ends steeply.
        c1=(x0+dx*.51,y0+dy*(.08 if u>.1 else .29));c2=(x0+dx*.9,y0+dy*.57)
        return [_pt(*a) for a in ([c2,c1,(x0,y0)] if reverse else [c1,c2,e])]
    colors=['canopyD','canopyA','canopyC','canopyA','canopyB']
    for i,(e0,e1) in enumerate(zip(ends,ends[1:])):
        w=e1[0]-e0[0];mid=((e0[0]+e1[0])/2,(e0[1]+e1[1])/2-12*u-2)
        dd='M'+_pt(x0,y0)+'C'+' '.join(rib(e0))+'Q'+_pt(*mid)+' '+_pt(*e1)+'C'+' '.join(rib(e1,True))+'Z'
        out+=path(dd,paint(colors[i]),'#283f44',2)
        out+=path('M'+_pt(*e0)+'Q'+_pt(*mid)+' '+_pt(*e1),'none','#b39872' if i!=2 else '#f3ad7a',2.4)
        # Stitched selvedge and fold / wet streak are stretched with each panel.
        out+=path('M'+_pt(e0[0]+.04*w,e0[1]-4)+'Q'+_pt(mid[0],mid[1]-7)+' '+_pt(e1[0]-.04*w,e1[1]-4),'none','#d8b591',.9,stroke_dasharray='2.4 3.8',opacity='.72')
        for j in range(4):
            k=(j+1)/5; ex=_lerp(e0[0],e1[0],k);ey=_lerp(e0[1],e1[1],k);s=.40+.06*(j%2)
            sx=_lerp(x0,ex,s);sy=y0+(ey-y0)*(s**1.6)
            out+=path('M'+_pt(sx,sy)+'Q'+_pt(_lerp(x0,ex,.68),y0+.40*(ey-y0))+' '+_pt(_lerp(x0,ex,.81),y0+.66*(ey-y0)),'none','#f9d2ad' if i==2 else '#d3d7b6',.8,opacity='.15')
    for ex,ey in ends:out+=ell(ex,ey+1,1.8,2.7,'#beab83','#37464b',.55)
    out+=path('M228 18L229 6Q230 2 232 6L234 18Z',paint('brass'),'#3f4846',1.4)+ell(230.8,20,8.2,3.3,'#6a7772','#25434d',1.2)
    return out

def _can(o,f):
    out=path('M118 86 C91 67 70 78 72 102 C77 126 98 143 121 151','none','#213d43',18)+path('M118 86 C92 71 77 79 79 101 C82 121 101 139 119 145','none',paint('cerm'),9)+path('M83 85C75 107 91 121 102 130','none','#b3a990',1.8)
    out+=path('M199 126 Q234 122 272 88 L304 48 L314 52 Q306 99 266 142 Q238 170 209 178Z',paint('cerm'),'#294349',3.5)+path('M224 151Q272 117 298 77','none','#78a397',2.2)
    out+=path('M291 48L313 35Q326 33 329 49L318 64Z',paint('brass'),'#594d41',2)+ell(318,44,14,9,'#a6926e','#765f46',2,transform='rotate(26 318 44)')
    for i in range(6):out+=ell(310+(i%3)*5,40+(i//3)*5,1.3,.95,'#605b49')
    out+=path('M107 100 Q100 92 110 78Q142 55 197 66Q214 72 218 96L230 176Q232 203 200 210Q151 223 119 206Q104 198 104 186Z',paint('cerm'),'#283e44',3.4)
    out+=path('M112 88 C111 -6 206 0 209 83','none','#20454d',13)+path('M112 85 C113 1 200 5 208 83','none',paint('brass'),6)+path('M134 30Q155 9 178 22','none','#e5c292',1.8)
    out+=ell(163,80,51,14,paint('inner'),'#66847b',2.4)
    if f>.28:
        q=(f-.28)/.72;out+=ell(164,87-7*q,23+24*q,2.4+7.2*q,paint('water'),'none',opacity=f'{.22+.65*q:.2f}')+path(f'M140 {86-6*q:.2f}q11 -3 25 -2','none','#aed0cb',1.15,opacity=f'{.3+.43*q:.2f}')
    out+=path('M113 81Q149 105 212 82','none','#a7a98c',2.2)
    out+=path('M110 112Q160 129 219 112 M110 183Q160 203 225 181','none','#94a18c',1.8)+path('M111 186Q172 205 226 184','none','#264a51',2.6)
    out+=_engrave_band(133,195,145,7,6,'#d0b17c','#3b6a68')+path('M137 96Q127 130 128 166','none','#bad0ab',2.4,opacity='.52')
    return out

def _plant(o,f):
    r=random.Random(78); out=''
    # Receding leaves first. Each stem carries opposite mint-like leaves so
    # plant and actor share a recognizable physical action on the reveal.
    for j in range(16):
        x=119+r.uniform(-16,16); y=174+r.uniform(-2,5); ex=116+r.uniform(-80,84);ey=r.uniform(20,109); curve=r.uniform(-13,13)
        out+=path(f'M{x:.1f} {y:.1f} Q{(x+ex)/2+curve:.1f} {(y+ey)/2:.1f} {ex:.1f} {ey:.1f}','none','#485d48',2.5)
        for k in range(2,9):
            q=k/9.; xx=_lerp(x,ex,q)+math.sin(q*math.pi)*curve*.6; yy=_lerp(y,ey,q); sl=(-1 if (k+j)%2 else 1);ww=(9+r.uniform(2,11))*(1.35-.59*q);hh=ww*r.uniform(.48,.77)
            tip=(xx+ww*sl,yy-hh);out+=path('M'+_pt(xx,yy)+'Q'+_pt(xx+ww*.47*sl,yy-hh*1.40)+' '+_pt(*tip)+'Q'+_pt(xx+ww*.68*sl,yy+hh*.28)+' '+_pt(xx,yy)+'Z',paint('leaf'),'#395a50',.85)+path('M'+_pt(xx+sl,yy-1)+'L'+_pt(xx+ww*.81*sl,yy-hh*.81),'none','#9ca675',.7,opacity='.74')
    out+=path('M56 176L180 176L165 251Q159 274 123 276Q85 278 72 255Z',paint('terra'),'#6b4d42',3.0)
    out+=path('M50 166Q117 148 187 166L183 186Q117 201 54 185Z',paint('terra'),'#755446',2.6)+ell(118,166,67,13,'#62483b','#c7926c',3)+path('M58 178Q115 194 181 178','none','#e7af7d',2)+path('M75 241Q117 255 167 243','none','#a77c62',1.6)
    return out

def _table(o,f):
    # Stained walnut café pedestal, octagonal carved feet, beaten brass tray-top.
    # A back foot and columns sit behind the centre strut (real T-junctions).
    out=path('M147 214 Q140 225 106 234L81 244Q78 253 91 254Q135 251 164 234L197 241L227 239Q235 232 218 227L188 215Z','#624c3c','#4b4240',2.7)
    out+=path('M155 183 C156 207 151 226 133 237L87 257Q76 260 75 274Q87 277 98 266L142 254Q164 251 172 236Q180 257 208 267L246 283Q254 289 267 281L260 267L216 242Q193 229 188 206L189 181Z',paint('wood'),'#453c3a',3)
    out+=path('M81 268Q94 258 129 248Q151 240 160 225 M185 225Q197 247 228 258L257 276','none','#b79060',2.2)+path('M141 249Q162 238 163 220 M192 239Q213 260 248 270','none','#5c4539',1.7)
    out+=path('M160 217 C151 214 153 207 160 204L159 192Q145 189 147 183L154 174Q156 169 152 161Q144 137 151 115L156 101Q154 95 145 87L146 72L193 70L194 84Q180 96 184 104Q195 133 186 158L182 172Q196 182 191 187L182 193L185 203Q194 211 182 217Z',paint('wood'),'#463c37',2.8)
    for y,xx in [(84,146),(91,152),(105,154),(171,155),(184,148),(193,159),(205,157),(214,159)]:
        rx=172-xx;out+=path(f'M{xx} {y}q{rx} 5.4 {rx*2} 0','none','#cc9b67',1.6)+path(f'M{xx+1} {y+2}q{rx-1} 5.6 {rx*2-2} 0','none','#69513e',1)
    for j in range(6):
        x=153+j*5.5; out+=path(f'M{x+2:.1f} 116q-4 21 -1 36','none','#5d483a',1.2)+path(f'M{x+3.4:.1f} 116q-3.9 21 -.8 34','none','#b18959',.95)
    out+=path('M42 67 Q167 41 300 64L295 78Q278 89 241 90Q198 91 181 99L158 99Q130 89 88 88Q53 86 45 79Z',paint('wood'),'#544139',3)
    out+=path('M52 78Q167 97 289 77','none','#c79964',1.8)
    # Top surface has a rolled outer lip and concentric hand-engraved decoration.
    out+=path('M7 48Q10 20 140 13Q269 5 326 34Q339 39 339 48L337 61Q320 79 226 84Q103 95 26 70Q7 64 7 48Z',paint('brass'),'#473d38',3.3)
    out+=ell(173,47,165,33,paint('brass'),'#ecd099',2.4)+ell(173,46.5,156.5,28.6,'none','#6d674d',1.7)+ell(173,46,149,26,'none','#d5b983',1.5)+ell(173,46,128,20.2,'none','#826843',1.05)+ell(173,46,117,18,'none','#c6ae77',.95)
    for i in range(60):
        a=math.radians(i*6); b=a+.034; rr=141
        def q(ang,r):return _pt(173+math.cos(ang)*r,46+math.sin(ang)*r*.156)
        out+=path('M'+q(a-.027,rr-4)+'L'+q(a,rr+2)+'L'+q(b,rr-4),'none','#dabe85',.95)
    out+=path('M15 61 Q77 91 204 85Q284 83 330 62','none','#d5b47c',2.0)+path('M23 64Q68 79 139 82','none','#ffdaa5',1.4)
    return out

def _saucer(o,f):
    out=path('M5 19 Q12 5 93 4 Q167 4 185 17 Q189 22 180 28 Q160 39 113 41 Q84 49 60 39 Q22 36 9 26Z','#a69e8b','#595752',1.8)
    out+=ell(95,18,89,13,'#e2d8bf','#d7c3aa',1.4)+ell(95,18,75,10,'none','#477374',1.7)+ell(95,18.6,64,8.5,'none','#bd995d',1.2)+ell(95,19,35,4,'#bebaa7','#c8c1ad',1.3)
    for i in range(28):
        a=math.tau*i/28;xx=95+80*math.cos(a);yy=18+11*math.sin(a);out+=ell(xx,yy,1.4,.7,'#668985')
    out+=path('M12 23Q38 35 82 33','none','#ffedca',1.25)+path('M62 37Q93 43 117 39','none','#8e978e',1.3)
    return out

_ART={'waterglass':lambda o,f:_glass(o,f,True),'saucer':_saucer,'table':_table,'glass':_glass,'tray':_tray,'basin':_basin,'umbrella':_umbrella,'can':_can,'plant':_plant}

def svg(kind,open_frac=1,fill=.45,res=2):
    W,H,_,_=SPECS[kind]; return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*res}" height="{H*res}" viewBox="0 0 {W} {H}"><defs>{DEFS}</defs>'+_ART[kind](_cl(open_frac),_cl(fill))+'</svg>').encode('utf-8')

@lru_cache(maxsize=1)
def _libs():
    rv=C.CDLL(CU.find_library('rsvg-2'));cv=C.CDLL(CU.find_library('cairo'));go=C.CDLL(CU.find_library('gobject-2.0'));v=C.c_void_p;i=C.c_int
    def fn(lib,key,r,args):
        f=getattr(lib,key);f.restype=r;f.argtypes=args;return f
    return (fn(rv,'rsvg_handle_new_from_data',v,[v,C.c_size_t,v]),fn(rv,'rsvg_handle_render_cairo',i,[v,v]),fn(cv,'cairo_image_surface_create',v,[i,i,i]),fn(cv,'cairo_create',v,[v]),fn(cv,'cairo_surface_flush',None,[v]),fn(cv,'cairo_image_surface_get_data',v,[v]),fn(cv,'cairo_image_surface_get_stride',i,[v]),fn(cv,'cairo_destroy',None,[v]),fn(cv,'cairo_surface_destroy',None,[v]),fn(go,'g_object_unref',None,[v]))

def _convert(content,W,H):
    try: new,render,cs,cc,flush,data,stride,dc,ds,unref=_libs()
    except (OSError,AttributeError):
        binary=shutil.which('inkscape');
        if not binary: raise RuntimeError('Render prop sources with librsvg/Cairo or install Inkscape, or supply the PNG prop atlas')
        png=subprocess.run([binary,'--pipe','--export-type=png','--export-filename=-'],input=content,capture_output=True,check=True).stdout
        return Image.open(io.BytesIO(png)).convert('RGBA')
    h=new(content,len(content),None); surf=cs(0,W,H);ctx=cc(surf)
    try:
        if not h or not render(h,ctx):raise ValueError('Cannot rasterize prop SVG')
        flush(surf);st=stride(surf); bits=C.string_at(data(surf),st*H); return Image.frombytes('RGBA',(W,H),bits,'raw','BGRa' if sys.byteorder=='little' else 'aRGB',st,1)
    finally:
        dc(ctx);ds(surf)
        if h:unref(h)

def _raster_prop(kind,o,f):
    """Bake a restrained, stable painted finish into the vector masters. The
    pigment field is fixed in prop coordinates, never regenerated per frame.
    Its low-frequency brush shapes follow grain, the glass remains transparent.
    """
    import numpy as np
    W,H,*_=SPECS[kind];im=_convert(svg(kind,o/32,f/20,2),W*2,H*2); arr=np.asarray(im).copy();h,w=arr.shape[:2]
    seed=137+sum((i+1)*ord(c) for i,c in enumerate(kind));rng=np.random.default_rng(seed)
    def field(sx,sy):
        low=Image.fromarray(rng.integers(20,236,size=(max(3,h//sy),max(3,w//sx)),dtype=np.uint8));return (np.asarray(low.resize((w,h),Image.Resampling.BICUBIC),dtype=np.float32)-127.)/90
    isglass=kind in ('glass','waterglass','saucer');f0=field(76,46);f1=field(19,5 if kind in ('table','basin','tray') else 12);f2=field(3,4)
    # Quietly warm top-left silver/brass, blue bottom-right bounce. This sits
    # below the hand-drawn highlights, not a bloom pasted across the entire set.
    Y,X=np.ogrid[:h,:w];edge=(1-X/w)*.45+(1-Y/h)*.55-.5
    strength=.40 if isglass else 1.; grain=(f0*3.0+f1*1.85+f2*.75)*strength;rgb=arr[:,:,:3].astype(np.float32)
    rgb+=grain[:,:,None]*(.36+.64*rgb/255.)+edge[:,:,None]*np.array([6.2,1.65,-3.25])[None,None,:]*strength
    arr[:,:,:3]=np.clip(rgb,0,255).astype(np.uint8);return Image.fromarray(arr,'RGBA')

def _settings(kind,open_frac,fill):return (int(round(_cl(open_frac)*32)) if kind=='umbrella' else 32,int(round(_cl(fill)*20)) if kind in ('glass','waterglass') else (int(round(_cl(fill)*5))*4 if kind in ('can','basin') else 9))
@lru_cache(maxsize=72)
def _original(kind,o,f):
    path_=ATLAS/f'{kind}-{o:02d}-{f:02d}.png'
    if path_.is_file():
        with Image.open(path_) as im:return im.convert('RGBA')
    return _raster_prop(kind,o,f)

@lru_cache(maxsize=96)
def _scaled(kind,w,o,f):
    W,H,_,_=SPECS[kind]; im=_original(kind,o,f);return im.resize((w,max(1,round(w*H/W))),Image.Resampling.LANCZOS)

def _local_anchors(kind,o,f):
    W,H,bx,by=SPECS[kind]; rows={
     'saucer':{'grip':(8,21),'rim':(95,18),'mouth':(95,18),'surface':(95,18),'left_rim':(5,18),'right_rim':(185,18)},
     'glass':{'grip':(47,116),'rim':(84,25),'mouth':(84,25),'water':(84,_lerp(186,48,f)),'left_rim':(26,25),'right_rim':(143,25)},
     'table':{'grip':(31,60),'surface':(173,46),'top':(173,46),'rim':(173,46),'mouth':(173,46),'left_rim':(8,47),'right_rim':(337,47)},
     'tray':{'grip':(20,59),'left_rim':(7,47),'right_rim':(350,47),'rim':(180,48),'mouth':(180,45),'surface':(180,41)},
     'basin':{'grip':(156,14),'handle':(156,14),'left_rim':(15,62),'right_rim':(302,62),'rim':(158,63),'mouth':(158,63),'water':(158,_lerp(77.5,63.3,f)),'surface':(158,_lerp(77.5,63.3,f))},
     'umbrella':{'grip':(228,303),'tip':(230,6),'hub':(230,_lerp(242,85,math.sin(_cl(o)*math.pi/2))),'left_rim':_umbrella_geom(o)[2][0],'right_rim':_umbrella_geom(o)[2][-1],'rim':(230,20),'mouth':(230,20),'canopy':(230,20),'runoff_left':_umbrella_geom(o)[2][1],'runoff_right':_umbrella_geom(o)[2][-2]},
     'can':{'grip':(80,103),'handle':(80,103),'top_grip':(156,17),'cord':(156,17),'rim':(163,80),'mouth':(163,80),'spout':(322,42),'tip':(322,42),'left_rim':(112,80),'right_rim':(212,81)},
     'plant':{'grip':(61,181),'rim':(118,164),'mouth':(118,164),'tip':(117,37),'left_rim':(51,166),'right_rim':(185,166),'soil':(118,163)},
    }['glass' if kind=='waterglass' else kind];return dict(rows,base=(bx,by),center=(W/2,H/2))

def _ptransform(p,base,sc,bx,by,co,si,fl):
    x=(p[0]-bx)*sc*(-1 if fl else 1);y=(p[1]-by)*sc;return (base[0]+co*x-si*y,base[1]+si*x+co*y)

def anchors(kind,base_xy,width,*,open_frac=1.,tilt=0.,flip=False,fill=.45,t=0.):
    W,H,bx,by=SPECS[kind]; o,f=_settings(kind,open_frac,fill);a=math.radians(tilt);co,si=math.cos(a),math.sin(a);s=round(width)/W
    return {k:_ptransform(v,base_xy,s,bx,by,co,si,flip) for k,v in _local_anchors(kind,o/32,f/20).items()}

def _composite(frame,im,xy):
    if frame.mode=='RGBA':frame.alpha_composite(im,xy)
    elif frame.mode=='RGB':frame.paste(im,xy,im)
    else:raise ValueError('Use an RGB or RGBA Pillow image')

def draw_prop(frame,kind,base_xy,width,*,open_frac=1.,tilt=0.,flip=False,fill=.45,t=0.):
    """Render a prop; e.g. a cup 70px wide with its foot at (800,750)."""
    w=max(1,int(round(width)));W,H,bx,by=SPECS[kind];o,f=_settings(kind,open_frac,fill);im=_scaled(kind,w,o,f);s=w/W;a=math.radians(tilt);co,si=math.cos(a),math.sin(a);center=(base_xy[0],base_xy[1]);
    if abs(tilt)<1e-7:
        if flip:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        _composite(frame,im,(round(center[0]-s*(W-bx if flip else bx)),round(center[1]-s*by)))
    else:
        # Post orientation is screen-space clockwise. Bounding box for the same
        # transform as returned anchors; no off-by-one rotation-centre drift.
        corners=[_ptransform((x,y),center,s,bx,by,co,si,flip) for x in (0,W) for y in (0,H)]
        x0=math.floor(min(x for x,y in corners))-1;y0=math.floor(min(y for x,y in corners))-1;x1=math.ceil(max(x for x,y in corners))+1;y1=math.ceil(max(y for x,y in corners))+1
        fx=-1 if flip else 1;tx=x0-center[0];ty=y0-center[1];M=(fx*co,fx*si,s*bx+fx*(tx*co+ty*si),-si,co,s*by-tx*si+ty*co)
        rotated=im.transform((x1-x0,y1-y0),Image.Transform.AFFINE,M,Image.Resampling.BICUBIC);_composite(frame,rotated,(x0,y0))
    return anchors(kind,center,w,open_frac=o/32,tilt=tilt,flip=flip,fill=f/20,t=t)


def _drop_sprite(w,h,head=False):
    # Request once at a fixed high resolution for silky tapered edges when a
    # droplet crosses the dark ceiling or a window. Head glint is offset.
    pre=ATLAS/f'droplet-{int(head)}.png'
    if pre.is_file():
        with Image.open(pre) as src:return src.convert('RGBA').resize((max(2,round(w)),max(2,round(h))),Image.Resampling.LANCZOS)
    if not head:
        d='M16 2 C17 9 25 19 25 25 C25 31 20 35 15 35 C7 35 5 28 7 23 C8 19 12 12 16 2Z'
    else:d='M16 1 Q19 3 18 10 C18 17 25 20 25 26C25 32 23 36 16 36C10 36 5 31 7 25C10 18 15 15 15 9Z'
    s='<svg xmlns="http://www.w3.org/2000/svg" width="64" height="76" viewBox="0 0 32 38"><defs>'+_grad('dd',[(0,'#618b92',.88),(24,'#d1e5d9',.98),(47,'#c5dcd2',.70),(83,'#77b4bc',.91),(100,'#315c69',.89)])+'</defs>'+path(d,paint('dd'),'#4c777e',1.15)+path('M12 23Q9 29 13 31','none','#fff3d7',2.15)+ell(20,29,1.55,1.35,'#bbd7d8')+'</svg>'
    im=_convert(s.encode(),64,76);return im.resize((max(2,round(w)),max(2,round(h))),Image.Resampling.LANCZOS)
_drop_sprite=lru_cache(maxsize=88)(_drop_sprite)

def _place_drop(frame,xy,width,height,head=False):
    w=max(2,round(width));h=max(2,round(height));_composite(frame,_drop_sprite(w,h,head),(round(xy[0]-w/2),round(xy[1]-h)))

def _splash(frame,center,strength=1.,scale=1.,speck=.5):
    """A low splayed crown, secondary satellite beads and elliptical wavefront."""
    if not 0<=strength<=1:return
    p=strength;s=max(.12,scale);rx=max(10,43*s);ry=max(8,32*s);w=math.ceil(rx*2+2);h=math.ceil(ry*2+2)
    # Small local supersampled patch; no whole-frame allocations.
    n=2;lay=Image.new('RGBA',(w*n,h*n));d=ImageDraw.Draw(lay);cx=w/2*n;cy=h/2*n
    def line(points,fill,width):d.line([(cx+x*s*n,cy+y*s*n) for x,y in points],fill=fill,width=max(1,round(width*s*n)),joint='curve')
    a=int(190*(1-p)**.7); edge=(126,185,189,a);light=(232,235,204,min(255,a+12))
    r=2.3+29.7*p**.73; hh=.20*r
    b=[cx-r*s*n,cy-hh*s*n,cx+r*s*n,cy+hh*s*n];d.arc(b,178,338,fill=(92,148,160,a),width=max(1,round(1.4*s*n)));d.arc(b,6,111,fill=light,width=max(1,round(1.1*s*n)))
    if p<.76:
        u=p/.76
        for k,(side,reach,height,late) in enumerate([(-1,22,16,.03),(1,25,19,.0),(-1,31,9,.07),(1,14,10,.10)]):
            q=max(0,(u-late)/(1-late));xx=side*reach*(.09+.91*q);yy=-4*height*q*(1-q)-1.6*(1-q)
            if q<.63:
                tail=max(0,q-.15); tx=side*reach*(.09+.91*tail);ty=-4*height*tail*(1-tail)-1.6*(1-tail);line([(tx,ty),(xx,yy)],edge,1.9)
            if q>0:
                rr=(1.9 if k%2==0 else 1.5)*(1-.35*q)*s*n; xx=cx+xx*s*n; yy=cy+yy*s*n;d.ellipse([xx-rr,yy-rr,xx+rr,yy+rr],fill=light)
    _composite(frame,lay.resize((w,h),Image.Resampling.LANCZOS),(round(center[0]-w/2),round(center[1]-h/2)))

def draw_drip(frame,t,start,end,*,period=.91,phase=0.,scale=1.,splash=True):
    """One deterministic periodic drip in three physical phases: pendant (14%),
    freefall with y ~ t², then a spreading splash & ring (26%). Phase is in
    SECONDS, not turns. t may be local shot time or continuous story clock.
    Returns phase, exact contact location and tip for coordination/QA.
    """
    if period<=0:raise ValueError('drip period must be positive')
    q=((t+phase)%period)/period; x0,y0=start; x1,y1=end;s=max(.11,scale); dx=x1-x0;dy=y1-y0
    w=9.2*s; h=15*s; release=.14;impact=.74
    if q<release:
        u=q/release;tip=(x0,y0+(3+7.7*u)*s);_place_drop(frame,tip,w*(.58+.38*u),h*(.37+.4*u),True);phase_name='pendant'
    elif q<impact:
        z=(q-release)/(impact-release); u=z*z*(.93+.07*z)
        tip=(x0+dx*z,y0+10.7*s+(dy-10.7*s)*u);strch=1+.45*z
        if dy<20*s:tip=(x0+dx*z,y0+dy*u)
        _place_drop(frame,tip,w/strch**.31,h*strch);phase_name='fall'
    else:
        u=(q-impact)/(1-impact);tip=tuple(end)
        if splash:_splash(frame,end,u,s)
        phase_name='impact'
    return {'phase':phase_name,'tip':tip,'impact':tuple(end),'cycle':q}

def draw_stream(frame,t,start,end,*,scale=1.,strength=1.,bow=0.,phase=0.):
    """Thin continuous watering-can stream. End anchored at soil/container;
    bow bends x near the middle, leaving both contacts pinned."""
    s=max(.10,scale);st=_cl(strength)
    if st<=0:return
    x0,y0=start;x1,y1=end;rx=max(12,abs(bow)+15);X=math.floor(min(x0,x1)-rx);Y=math.floor(min(y0,y1)-7*s);W=max(1,math.ceil(abs(x1-x0)+2*rx+3));H=max(1,math.ceil(abs(y1-y0)+19*s));n=2
    lay=Image.new('RGBA',(W*n,H*n));d=ImageDraw.Draw(lay)
    for j in range(3):
        pts=[]
        for i in range(29):
            u=i/28; xx=x0+(x1-x0)*u+math.sin(u*math.pi)*(bow+(j-1)*1.5*s+math.sin(u*15-t*7+phase)*(1.1*j*s));yy=y0+(y1-y0)*u*u
            pts.append(((xx-X)*n,(yy-Y)*n))
        d.line(pts,fill=[(64,110,123,round(123*st)),(148,194,193,round(223*st)),(233,236,216,round(136*st))][j],width=max(1,round(s*(3-j*.8)*n)),joint='curve')
    _composite(frame,lay.resize((W,H),Image.Resampling.LANCZOS),(X,Y));_splash(frame,end,(t*2.7+phase)%1,s*.75)

def draw_puddle(frame,center_xy,width,t,*,opacity=.6):
    """Teal reflection foil whose ripple only deforms brightness. Contact points
    are not moved. Highlights flow while the puddle outline remains stationary."""
    w=max(3,round(width));h=max(4,round(w*.185));n=2;ww=w*n;hh=h*n;c=(ww*.5,hh*.5);im=Image.new('RGBA',(ww,hh));d=ImageDraw.Draw(im);o=_cl(opacity)
    pts=[]
    for i in range(140):
        a=i*math.tau/140;r=.935+.035*math.sin(3*a+1)+.023*math.sin(7*a-.2)+.007*math.sin(13*a)
        pts.append((c[0]+math.cos(a)*(ww*.485)*r,c[1]+math.sin(a)*(hh*.45)*r))
    d.polygon(pts,fill=(38,78,87,int(122*o)));d.line(pts[67:117],fill=(174,201,187,int(186*o)),width=max(1,round(ww*.006)));d.line(pts[6:61],fill=(113,148,153,int(167*o)),width=max(1,round(ww*.004)))
    for j in range(4):
        xx=ww*(.16+j*.145);yy=hh*(.40+.09*math.sin(j*2.3)+.025*math.sin(t*.73+j));d.line([(xx,yy),(xx+ww*.09,yy+hh*.02),(xx+ww*.14,yy-hh*.016)],fill=(203,199,166,int((48+j*5)*o)),width=max(1,round(ww*.005)))
    _composite(frame,im.resize((w,h),Image.Resampling.LANCZOS),(round(center_xy[0]-w/2),round(center_xy[1]-h/2)))

@lru_cache(maxsize=24)
def _rain_seeds(n):
    rng=random.Random(149+int(n)); return tuple((rng.random(),rng.random(),rng.uniform(.08,.28),rng.uniform(.018,.045),rng.uniform(.31,.88)) for _ in range(n))

def draw_window_rain(frame,box,t,*,strength=.7):
    """Animate only WITHIN a (left,top,right,bottom) window. Deterministic
    streak positions; high glint and soft edges, with no screenwide flash."""
    x,y,xx,yy=[round(v) for v in box];w=max(1,xx-x);h=max(1,yy-y);st=_cl(strength);layer=Image.new('RGBA',(w,h));d=ImageDraw.Draw(layer)
    for u,v,s,length,br in _rain_seeds(21):
        q=(v+t*s*(.4+.60*st))%1.12-.06;px=(u+(q-v)*.027)%1*w;py=q*h;tail=h*length*(.5+.7*st)
        d.line([(px+tail*.13,py-tail),(px,py)],fill=(177,213,205,round(67*st*br)),width=max(1,round(w/470)))
        if br>.6:d.ellipse((px-1.05,py-1.0,px+.7,py+1.5),fill=(206,228,207,round(114*br*st)))
    _composite(frame,layer,(x,y))


def build_atlas(where=None):
    where=ATLAS if where is None else where
    """Prebake all render states as portable PNGs; no runtime SVG dependency."""
    where=Path(where);where.mkdir(parents=True,exist_ok=True);rows=[]
    for kind,(W,H,_,_) in SPECS.items():
        vals=[(a,9) for a in range(33)] if kind=='umbrella' else ([(32,f) for f in range(21)] if kind in ('glass','waterglass') else ([(32,g) for g in range(0,21,4)] if kind in ('can','basin') else [(32,9)]))
        for o,f in vals:
            file=where/f'{kind}-{o:02d}-{f:02d}.png';im=_raster_prop(kind,o,f);im.save(file,compress_level=6);rows.append(file)
    # Separate accents eliminate a need for any external renderer at runtime.
    for hd in (False,True):
        im=_drop_sprite(64,76,hd);im.save(where/f'droplet-{int(hd)}.png')
    return rows


def draw_canopy_bead(frame,t,base_xy,width,*,open_frac=1.,tilt=0.,flip=False,side='right',period=.72,phase=0.,scale=1.):
    """A glint travels along the *same cubic seam* drawn on the umbrella.
    Useful between ceiling drop and falling runoff. `side` selects the second
    rib from that edge, whose exit is the corresponding runoff anchor."""
    if side not in ('left','right'):raise ValueError('side must be left or right')
    W,H,bx,by=SPECS['umbrella'];o,_=_settings('umbrella',open_frac,.45);half,apex,ends=_umbrella_geom(o/32);ex,ey=ends[1 if side=='left' else -2];x0,y0=apex;dx=ex-x0;dy=ey-y0;u=math.sin(o/32*math.pi/2)
    def cv(v):
        q=1-v;return (x0+dx*(3*q*q*v*.51+3*q*v*v*.9+v**3),y0+dy*(3*q*q*v*(.08 if u>.1 else .29)+3*q*v*v*.57+v**3))
    q=((t+phase)%period)/period;p=min(1,(q/.84)**1.2);pos=cv(p)
    theta=math.radians(tilt);co,si=math.cos(theta),math.sin(theta);sc=round(width)/W
    tf=lambda z:_ptransform(z,base_xy,sc,bx,by,co,si,flip)
    cur=tf(pos);pre=tf(cv(max(0,p-.065)));a=(_cl((1-q)/.13) if q>.84 else min(1,q/.06));s=max(.15,scale)
    if a>.01:
        l=math.floor(min(pre[0],cur[0])-6*s);top=math.floor(min(pre[1],cur[1])-6*s);w=max(4,math.ceil(abs(pre[0]-cur[0])+12*s));h=max(4,math.ceil(abs(pre[1]-cur[1])+12*s));lay=Image.new('RGBA',(w*2,h*2));d=ImageDraw.Draw(lay)
        def xy(z):return ((z[0]-l)*2,(z[1]-top)*2)
        d.line([xy(pre),xy(cur)],fill=(166,211,206,round(148*a)),width=max(1,round(2.0*s)));cx,cy=xy(cur);rr=3.2*s;d.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),fill=(207,232,218,round(213*a)));_composite(frame,lay.resize((w,h),Image.Resampling.LANCZOS),(l,top))
    return cur

def draw_cord(frame,start,end,*,sag_px=0.,scale=1.,t=0.):
    """A tensioned braided cord from hand or ceiling to can['cord']. Positive
    sag bends laterally; end point stays exactly attached even during lowering."""
    x0,y0=start;x1,y1=end; pad=abs(sag_px)+5;left=math.floor(min(x0,x1)-pad);top=math.floor(min(y0,y1)-4);w=max(1,math.ceil(abs(x1-x0)+2*pad));h=max(1,math.ceil(abs(y1-y0)+9));im=Image.new('RGBA',(w*2,h*2));d=ImageDraw.Draw(im);x0-=left;x1-=left;y0-=top;y1-=top;sc=max(.15,scale);length=math.hypot(x1-x0,y1-y0)
    def pos(q):return (2*(_lerp(x0,x1,q)+sag_px*math.sin(math.pi*q)),2*_lerp(y0,y1,q))
    pts=[pos(i/30) for i in range(31)];d.line(pts,fill=(57,48,43,245),width=max(2,round(5.6*sc)),joint='curve');d.line([(x-1*sc,y) for x,y in pts],fill=(161,129,88,245),width=max(1,round(2.8*sc)),joint='curve');cnt=max(1,round(length/(9*sc)))
    for j in range(cnt):
        xx,yy=pos((j+.25)/cnt);d.line([(xx-1.4*sc,yy),(xx+1.0*sc,yy+2.6*sc)],fill=(200,175,123,171),width=max(1,round(sc)))
    _composite(frame,im.resize((w,h),Image.Resampling.LANCZOS),(left,top))

@lru_cache(maxsize=80)
def _shadow_src(w,h,a):
    ww,hh=w+2*max(3,h),h*3+4; mask=Image.new('L',(ww,hh));d=ImageDraw.Draw(mask);m=ww/2;n=hh/2
    d.ellipse((m-w*.48,n-h*.42,m+w*.48,n+h*.42),fill=round(a*.56)); soft=mask.filter(ImageFilter.GaussianBlur(max(1,h*.25)));d=ImageDraw.Draw(soft);d.ellipse((m-w*.31,n-h*.20,m+w*.31,n+h*.21),fill=round(a*.76));soft=soft.filter(ImageFilter.GaussianBlur(max(.45,h*.082)));lay=Image.new('RGBA',(ww,hh),(47,42,41));lay.putalpha(soft);return lay

def draw_contact_shadow(frame,base_xy,width,*,height=None,opacity=.49):
    """Soft contact at the actual surface under a stationary prop. Omits all
    shadow if held; caller decides the supporting floor/table."""
    w=max(2,round(width));h=max(2,round(w*.135 if height is None else height));im=_shadow_src(w,h,round(255*_cl(opacity)));_composite(frame,im,(round(base_xy[0]-im.width*.5),round(base_xy[1]-im.height*.5)))
