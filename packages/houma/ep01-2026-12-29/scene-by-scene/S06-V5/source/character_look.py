"""Houma / café: two-light painted character materials.

Install on an *isolated* prior performance module, before drawing. The instance
patches only its in-memory part transforms; no original file or art is edited.
Existing poses, source pupils, mouth art, IK and return coordinates are unchanged.
The material layers are baked in original part coordinates and mirrored according
to screen facing. A warm café practical lights from upper screen left; cold window
light strikes the opposite silhouette. On the terrace those light roles reverse.
"""
from functools import lru_cache
from zlib import crc32
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd

PRESETS={'cafe','terrace','window','amber'}
_F=np.float32
def C(x):return np.clip(x,0,1)
def _smooth(a,b,x):
    y=C((x-a)/(b-a));return y*y*(3-2*y)
def _ga(x,y,cx,cy,wx,wy):
    return np.exp(-((x-cx)/wx)**2-((y-cy)/wy)**2)
def _normbox(x,y,mask):
    yy,xx=np.nonzero(mask)
    if not len(xx):return x*0,y*0,1.,1.
    l,r=int(xx.min()),int(xx.max());t,b=int(yy.min()),int(yy.max())
    return (x-(l+r)*.5)/max(1,(r-l)*.5),(y-(t+b)*.5)/max(1,(b-t)*.5),max(1.,r-l),max(1.,b-t)
def _paper(w,h,seed):
    rng=np.random.default_rng(seed)
    def field(sx,sy):
        a=rng.normal(126,32,(max(3,int(h/sy)),max(3,int(w/sx)))).clip(0,255).astype('uint8')
        return (np.asarray(Image.fromarray(a).resize((w,h),Image.Resampling.BICUBIC),dtype=_F)-126)/32
    return (field(30,19)*1.5+field(10,4)*.85+field(3,2)*.55+rng.normal(0,.48,(h,w))).astype(_F)
def _field(im,n,k,flip,preset):
    """Build RGB multiplication/addition maps using material-specific geometry."""
    ar=np.asarray(im); h,w=ar.shape[:2]; x,y=np.meshgrid(np.arange(w,dtype=_F),np.arange(h,dtype=_F))
    rgb=ar[:,:,:3].astype(_F);r,g,b=rgb.transpose(2,0,1); mask=ar[:,:,3]>28
    X,Y,ww,hh=_normbox(x,y,mask)
    # A positive lx points to the right side of the material in source space.
    lx=(.68 if preset in ('terrace','window') else -.74)*(-1 if flip else 1)
    mint=(preset in ('terrace','window'))
    ly=-.51; lz=.49
    seed=crc32((n+' '+k.split('-')[0]).encode())
    paper=_paper(w,h,seed)
    thick=nd.distance_transform_edt(mask).astype(_F)
    shadow=1-_smooth(0,.14*ww,thick)
    # Nonintersecting silhouette-bound paint; alpha is never changed.
    M=np.ones((h,w,3),_F);A=np.zeros((h,w,3),_F)
    M[:]=(.91,.91,.94); A[:]=paper[:,:,None]*.58
    def paint(m,mul,add):
        ma=m[:,:,None];M[:]=M*(1-ma)+np.broadcast_to(mul,M.shape)*ma
        A[:]=A*(1-ma)+np.broadcast_to(add,A.shape)*ma
    def form(nx,ny,zwidth=1):
        nz=np.sqrt(C(1-(nx*.93)**2-(ny*.94)**2))*zwidth
        d=nx*lx+ny*ly+nz*lz
        return d,_smooth(-.46,.66,d),nz
    # Edge turn and diffuse mixing; fine paper in object coordinates, no sparkle.
    def mat(nx,ny,mask,typ,depth=.96):
        d,lit,nz=form(nx,ny,depth)
        hi=_smooth(.43,.92,d);rim=(1-_smooth(.06,.37,nz))*(.32+.68*C(nx*lx+ny*ly+.6))
        cool=(1-_smooth(.05,.78,nz))*C(-nx*lx*1.38-.02)
        fold=(.88+.12*lit) if typ=='cloth' else 1.
        v=(.56+.48*lit+.05*hi)*fold
        m=v[:,:,None]*np.array([1.01,.98,.94],_F)
        add=paper[:,:,None]*np.array([1.0,.90,.76],_F)
        tint=(np.array([2,15,23]) if not mint else np.array([18,10,4]))
        add=add+cool[:,:,None]*tint
        add+=rim[:,:,None]*np.array([14,17,14] if not mint else [6,17,21],_F)
        add+=hi[:,:,None]*np.array([7,7,5] if not mint else [1,8,12],_F)
        paint(mask,m,add);return d,lit,nz
    if k.startswith('head'):
        # All expressions retain the same underlying amber face and accessories.
        skin=(r>145)&(r>g*1.05)&(g>b*1.18)&(g>90)&mask
        nx,ny,sw,sh=_normbox(x,y,skin)
        head_s=.5+.5*lx/abs(lx)
        ink=C((143-np.maximum.reduce([r,g,b]))/30)*mask
        # Begin with a curved whole-head substrate. It gives side of head, cap,
        # fabric and edge ink compatible lighting before separating materials.
        d,li,nz=mat(X,Y,mask.astype(_F),'skin')
        # Skin formulas use facial ellipse, not the cap silhouette.
        d,li,nz=form(nx,ny,.98)
        hot=_smooth(.41,.91,d)
        # Three gouache wash planes with gently brushed (not perfectly analytic) edges.
        nudge=.017*paper
        pen=_smooth(-.10,.30,d+nudge)
        band=_smooth(-.49,-.12,d+nudge*.7)
        light=.55+.12*band+.17*pen+.19*li+.05*hot
        cool=(1-_smooth(.15,.71,nz))*C(-nx*lx*1.70+.10)
        warmrim=(1-_smooth(.06,.42,nz))*C(nx*lx*1.29+ny*ly*.21)
        # The brim/hijab throws a shadow on the forehead, travelling down the
        # actual border (not a rectangle or whole-head y gradient).
        top=np.argmax(skin,axis=0).astype(_F)
        good=np.where(skin.any(axis=0))[0]
        if len(good):
            top=np.interp(np.arange(w),good,top[good]);top=nd.gaussian_filter1d(top,max(1,sw*.018))
        under=C((y-top[None,:])/max(1,sh))
        brim=(np.exp(-((under-.010)/.068)**2) if n!='taher' else np.zeros_like(x))
        # only upper head border, not side near ear or chin.
        brim*=C((.3-ny)*2.1)*C(1.45-np.abs(nx))
        light-=.088*brim
        # A soft plane of red ochre unmasks the cheek(s) without drawing noses.
        cheek0=(_ga(nx,ny,-.46,.17,.32,.28)+_ga(nx,ny,.58,.13,.27,.26))
        cheek=cheek0*(.55+.45*li)
        warm=hot*.65+warmrim*.78
        m=light[:,:,None]*np.array([1.008,.970,.927],_F)
        m-=brim[:,:,None]*np.array([.006,.022,.028],_F)
        a=paper[:,:,None]*np.array([1.2,1.04,.85],_F)
        a+=cool[:,:,None]*np.array([4,20,26] if not mint else [22,12,4],_F)
        a+=warm[:,:,None]*np.array([11,14,12] if not mint else [3,14,19],_F)
        a+=cheek[:,:,None]*np.array([10,-8,-9],_F)
        a+=np.exp(-((d-.02)/.145)**2)[:,:,None]*np.array([7,-3,-4],_F)
        # A relief wash along the lower cheek, broad enough for phone playback.
        a+=_ga(nx,ny,.61 if lx>0 else -.62,.31,.28,.36)[:,:,None]*np.array([8,5,0],_F)
        skinmask=nd.gaussian_filter(nd.binary_fill_holes(skin).astype(_F),.65)
        paint(skinmask,m,a)
        # Ink is pigment, not crushed black. The thin near edge catches the
        # material light, leaving eyes/brows and moustache readable.
        inklit=.72+.25*li;inkedge=_smooth(0,6,8-thick)
        paint(ink*(1-skinmask),inklit[:,:,None]*np.array([1.,1.00,1.09]),
              (paper*.40)[:,:,None]+(inkedge*(.35+.65*hot))[:,:,None]*np.array([13,12,10]))
        white=C((np.minimum.reduce([r,g,b])-185)/42)*mask
        eyeadd=paper[:,:,None]*.28+li[:,:,None]*np.array([8,7,5])
        paint(white*(1-skinmask),(.88+.095*li)[:,:,None]*np.array([.999,1.,1.02]),eyeadd)
        # Pigment placement for caps and scarf, excluding face and features.
        if n=='amin': acc=(r>110)&(r>g*1.42)&(g<125)&(y<h*.49)&mask
        elif n=='hassan':acc=(b>g*.95)&(g>r*.82)&(y<h*.46)&mask
        elif n=='souad':acc=(r>83)&(r>g*1.24)&(b>g*1.09)&mask
        else:acc=np.zeros_like(mask)
        if acc.any():
            ax,ay,aw,ah=_normbox(x,y,acc);ad,al,az=form(ax,ay,.93)
            shape=.66+.38*al+np.exp(-((ad-.63)/.25)**2)*.045
            # Rounded brushed thread follows the cap dome/scarf wrapping.
            stroke=np.sin((ax*.31+ay+(.23 if n=='souad' else -.17)*ax**2)*ah*.93)
            dab=(stroke*.60+paper*.86)
            if n=='souad':
                sweep=np.exp(-((ay+.41-.36*ax**2)/.036)**2)*C(.91-np.abs(ax))
                skim=np.exp(-((ay+.44-.36*ax**2)/.019)**2)*C(.89-np.abs(ax))
            else:
                sweep=np.exp(-((ax+.19*ay+.17)/.041)**2)*C(.92-np.abs(ay))
                skim=np.exp(-((ax+.19*ay+.222)/.015)**2)*C(.90-np.abs(ay))
            shape=shape-.048*sweep+.035*skim
            ahot=_smooth(.42,.89,ad)
            satin=(1-az)**2*C(-ax*lx*1.45)*np.array(1.)
            add=dab[:,:,None]+ahot[:,:,None]*np.array([10,9,8])+satin[:,:,None]*np.array([9,15,21])
            paint(nd.gaussian_filter(acc.astype(_F),.6),shape[:,:,None],add)
        if n=='taher':
            # Distinct reflected café panes in the upper lens quadrants, never
            # two opaque 'glowing' lenses. The pupils and frames remain ink.
            ax=x/w;ay=y/h; pane=np.zeros_like(x)
            for cx,cy,rx,ry in ((.239,.49,.19,.210),(.731,.49,.205,.216)):
                u=(ax-cx)/rx; v=(ay-cy)/ry; circ=C((.96-u*u-v*v)*9)
                panes=(np.exp(-((u+v*.50+.59)/.070)**2)+.49*np.exp(-((u+v*.50+.38)/.047)**2))*C((-v+.15)*1.9)
                pane+=circ*panes
            A+=C(pane)[:,:,None]*np.array([5.8,13.8,15.3])*skinmask[:,:,None]
    elif k=='torso':
        d,li,nz=mat(X,Y,mask.astype(_F),'cloth')
        # Three tapered, garment-relative fold pairs (shadow trough + turned hem).
        # The existing horizontal stripes and silhouette stay absolutely unchanged.
        ab=np.abs(X); lower=_smooth(.0,.78,Y); f=np.zeros_like(x)
        for sign in (-1,1):
            line=sign*(.86-.36*C((Y+.1))*C(1.17-Y))
            f-=np.exp(-((X-line)/.035)**2)*lower*C(1.07-Y)*.15
            f+=np.exp(-((X-line+sign*.048)/.045)**2)*lower*C(1.07-Y)*.10
        oc=_ga(X,Y,0,-.79,.80,.46)*.22
        hem=_smooth(.62,.95,Y)*.07
        M*= (1+f-oc-hem)[:,:,None]
        # Sparse twill with a broad uneven wash so it stays stable under scaling.
        clothgrain=(.94*np.sin(x*1.24+y*.65)+.63*np.sin(y*1.61-x*.31))*_smooth(4,16,thick)
        A+=clothgrain[:,:,None]+np.exp(-((Y-.855-.05*X*X)/.030)**2)[:,:,None]*np.array([3.0,2.1,1.5])
    elif k.startswith(('hand','foot','arm','leg')):
        # A bevel on the black-brown hand/limb gives the original economical
        # silhouettes a readable cylinder, cuff, wrist and weighted fingers.
        ds=nd.gaussian_filter(thick, max(.70,min(4.5,ww*.046)))
        dy,dx=np.gradient(ds);nx=-dx;ny=-dy
        tube=.65*C(2*ds/max(1,ds.max()))+.35;dd=nx*lx+ny*ly+tube*.38
        lit=_smooth(-.65,.71,dd);rim=(1-_smooth(1,max(2,min(ww,hh)*.115),thick))*(.3+.7*lit)
        v=.70+.38*lit
        ad=lit[:,:,None]*np.array([8,5,3])+rim[:,:,None]*np.array([13,12,9])+paper[:,:,None]*.56
        ad+=(1-lit)[:,:,None]*np.array([0,2,5])
        if k.startswith('hand'):
            side=-1 if 'left' in k else 1
            knuckle=_ga(X,Y,-side*.30,-.12,.27,.39)+.60*_ga(X,Y,side*.26,.31,.25,.30)
            ad+=knuckle[:,:,None]*np.array([10,7.0,5.5])
        paint(mask.astype(_F),v[:,:,None],ad)
    return np.ascontiguousarray(np.uint8(np.clip(M*128,0,255))),np.int16(np.rint(A)).astype(np.int8)
def _apply(im,field):
    # OpenCV-free, deterministic on both Intel/ARM: bounded int16 then clip.
    q=np.asarray(im);a=q.copy();m,b=field
    a[:,:,:3]=np.uint8(np.clip(((q[:,:,:3].astype(np.int32)*m+64)>>7)+b,0,255))
    return Image.fromarray(a)
def _glove(img,k):
    """Paint the old glove at its registered socket. Replace the open mitten by
    a small four-finger graphic, and articulate the grip/fist with thumb and
    finger folds. Grip gap/point are never relocated. All paint is scaled to
    the existing cropped glove bounds and flips with the original hand.
    """
    l,t,r,b=img.getbbox();w=max(1,r-l);h=max(1,b-t);S=4
    canvas=Image.new('RGBA',(w*S,h*S));d=ImageDraw.Draw(canvas)
    left='-left-' in k
    def uv(a):
        return tuple(((1-a[0]) if left else a[0])*w*S if i==0 else a[1]*h*S for i in (0,1))
    def path(start,curves):
        points=[np.array(start,float)]
        for cp0,cp1,to in curves:
            o=points[-1];a=np.array(cp0);be=np.array(cp1);c=np.array(to)
            for u in np.linspace(0,1,13)[1:]:points.append(o*(1-u)**3+3*a*u*(1-u)**2+3*be*u*u*(1-u)+c*u**3)
        return [uv(pt) for pt in points]
    def stroke(start,curves,col,ww):
        d.line(path(start,curves),fill=col,width=max(1,round(ww*w*S)),joint='curve')
    def scallop(start,curves):
        pts=path(start,curves);d.polygon(pts,fill=(76,42,29,255));d.line(pts+[pts[0]],fill=(43,28,25,255),width=max(2,round(.041*w*S)),joint='curve')
    if k.endswith('-open'):
        # A compact palm with three scalloped fingers and one opposable thumb.
        # Reuse actual wrist pivot band at top; no knuckles extend past the source image.
        scallop((.42,.02),[
          ((.65,-.015),(.76,.046),(.74,.135)),((.70,.20),(.71,.24),(.80,.30)),
          ((.90,.35),(.97,.39),(.975,.48)),((.97,.53),(.93,.55),(.87,.51)),
          ((.82,.48),(.80,.46),(.78,.46)),((.79,.54),(.83,.72),(.75,.86)),
          ((.72,.915),(.65,.93),(.59,.91)),((.57,.90),(.57,.878),(.56,.872)),
          ((.53,.965),(.48,.99),(.41,.975)),((.36,.97),(.35,.946),(.35,.913)),
          ((.30,.97),(.24,.962),(.20,.91)),((.13,.81),(.11,.74),(.12,.62)),
          ((.12,.52),(.09,.44),(.12,.351)),((.17,.24),(.23,.20),(.28,.165)),
          ((.30,.09),(.31,.04),(.42,.02))])
        stroke((.57,.87),[((.59,.81),(.60,.77),(.60,.72))],(43,27,23,255),.024)
        stroke((.35,.915),[((.36,.86),(.36,.81),(.35,.765))],(43,27,23,255),.024)
        stroke((.79,.46),[((.72,.44),(.66,.43),(.59,.43))],(50,30,26,255),.027)
        stroke((.21,.43),[((.22,.37),(.25,.33),(.30,.31))],(115,68,43,255),.052)
        stroke((.43,.59),[((.51,.62),(.58,.63),(.66,.62))],(86,49,32,255),.037)
    else:
        existing=img.crop((l,t,r,b)).resize(canvas.size,Image.Resampling.LANCZOS)
        canvas.alpha_composite(existing);d=ImageDraw.Draw(canvas)
        # Paint stays inside the original material; especially the grip slot.
        for j in range(3):
            u=.25+j*.173;y=.69+.057*np.sin(j*1.7)
            stroke((u,y),[((u+.055,y-.037),(u+.109,y-.032),(u+.131,y+.014))],(99,58,38,255),.042)
            stroke((u,y+.051),[((u+.046,y+.01),(u+.10,y+.011),(u+.12,y+.045))],(42,27,25,255),.026)
        stroke((.35,.27),[((.45,.25),(.55,.29),(.63,.34))],(92,53,36,255),.044)
        canvas.putalpha(existing.getchannel('A'))
    out=Image.new('RGBA',img.size);out.alpha_composite(canvas.resize((w,h),Image.Resampling.LANCZOS),(l,t))
    return out
@lru_cache(maxsize=54)
def _show_mesh(w,h,step):
    # Internal facial rotation: perspective is expressed as a parallax of
    # nearer facial features relative to the contour. Pivots, edge silhouette
    # and contact do not move. The amount is only ±4.3% of head width.
    nx,ny=11,10; xs=np.linspace(0,w,nx+1).round().astype(int)
    ys=np.linspace(0,h,ny+1).round().astype(int)
    def src(x,y):
        u=(x/w-.52)/.47;v=(y/h-.57)/.42
        bulge=max(0.,1-u*u-v*v)**1.65
        return (x-step/12*w*.043*bulge, y-.65*abs(step/12)*bulge)
    g=[]
    for x0,x1 in zip(xs[:-1],xs[1:]):
        for y0,y1 in zip(ys[:-1],ys[1:]):
            coords=[src(x0,y0),src(x0,y1),src(x1,y1),src(x1,y0)]
            g.append(((int(x0),int(y0),int(x1),int(y1)),tuple(v for pt in coords for v in pt)))
    return g

def _eye_fields(raw,n,e,flip,pr):
    """Calculate eye lens relief on the actual white islands, not whole face.
    Using dynamic source whites later prevents a static painted 'ghost pupil'
    on gaze changes. Mouth/teeth are intentionally separate.
    """
    a=np.asarray(raw);h,w=a.shape[:2];r,g,b=a[:,:,:3].transpose(2,0,1)
    yy,xx=np.mgrid[:h,:w]; amb=(pr not in ('terrace','window'))
    # eyes sit between brim/brows and mouth. Restrict to two substantial sclerae.
    b0=(r>193)&(g>190)&(b>175)&(np.abs(r.astype('int16')-b)<51)&(a[:,:,3]>200)&(yy>h*.26)&(yy<h*.69)
    lab,count=nd.label(b0);items=[]
    for k,sl in enumerate(nd.find_objects(lab),1):
        if sl is None:continue
        ys,xs=sl;hh,ww=ys.stop-ys.start,xs.stop-xs.start
        if ww<13 or hh<8 or ww>w*.44 or hh>h*.41:continue
        m=(lab[sl]==k)
        if int(m.sum())<160:continue
        # Curve each eyeball; source lighting stays warm off-white in café,
        # colder at terrace window. AO under upper lid travels with eye mass.
        row,col=np.mgrid[:hh,:ww].astype(_F)
        x=(col/ww-.5)*2;y=(row/hh-.5)*2
        z=np.sqrt(C(1-x*x*.87-y*y*.88))
        cx=((.57 if not amb else -.54)*(-1 if flip else 1))
        d=x*cx-y*.41+z*.60
        v=.79+.19*_smooth(-.43,.73,d)+.028*_smooth(.60,1.02,d)
        roof=np.argmax(m,axis=0);dy=(row-roof[None,:])/max(1,hh)
        v-=.052*np.exp(-(dy/.135)**2)
        colbase=np.array([253,247,232] if amb else [233,246,246],dtype=_F)
        col=np.uint8(np.clip(v[:,:,None]*colbase,0,255))
        o=np.ones((hh,ww),np.uint8)*255
        items.append(((int(xs.start),int(ys.start)),Image.fromarray(np.dstack([col,o]))))
    return items
def _eye_glaze(im,raw,n,e,gx,gy,blink,pr,flip,fields,eye_units):
    # Only repaint opaque bright source pixels inside the native eye islands;
    # whites are softly modelled, pupils and existing ink are untouched.
    for (x0,y0),patch in fields:
        x1=x0+patch.width;y1=y0+patch.height
        a=np.asarray(raw.crop((x0,y0,x1,y1))).astype(np.int16)
        r,g,b=a[:,:,:3].transpose(2,0,1)
        m=C((np.minimum.reduce([r,g,b])-182)/48)*C((61-np.abs(r-b))/19)*(a[:,:,3]/255.)
        im.paste(patch,(x0,y0),Image.fromarray(np.uint8(m*255)))
    if e not in ('neutral','shocked') or (e=='neutral' and blink>=4):return im
    d=ImageDraw.Draw(im); warm=(249,226,169,255) if pr=='cafe' else (177,222,225,255)
    # Reflections in both eyes come from the SAME practical, and actually move
    # with the pupil unlike fixed dots pasted over the eye socket.
    for pup,box,ctr,_ in eye_units:
        pw=pup.width*(1.48 if n=='amin' and e=='neutral' else 1.)
        ph=pup.height*(1.48 if n=='amin' and e=='neutral' else 1.)
        cx=ctr[0]+round(gx*.9);cy=ctr[1]+round(gy*.75)
        rad=max(1.,pw*.075); u=(1 if flip else -1)*(1 if pr=='cafe' else -1)
        x=cx+u*pw*.105; y=cy-ph*.158
        ix=int(x);iy=int(y)
        if raw.getpixel((ix,iy))[0]<155:
            d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=warm)
            if pw>25:d.point((round(x-u*.23*pw),round(y+.32*ph)),fill=(132,104,77,255))
    return im
def shade_actor(im, preset='cafe', flip=False):
    """Standalone fallback for a tightly cropped RGBA prop/character tile.
    Rig users should call install instead for material masks, tracked highlights
    and correct face geometry. No full-screen processing is ever necessary."""
    if im.mode!='RGBA':raise ValueError('shade_actor expects RGBA')
    bbox=im.getbbox()
    if not bbox:return im.copy()
    tile=im.crop(bbox);f=_field(tile,'generic','torso',flip,preset)
    out=im.copy();out.paste(_apply(tile,f),bbox[:2]);return out
def install(P,preset='cafe'):
    """Preserve draw_actor and Pose interface; call after importing performance."""
    if preset not in PRESETS:raise ValueError(preset)
    if hasattr(P,'_phase2_light'):
        set_light(P,preset);return P
    P._phase2_light=preset
    oldpart=P._part
    oldhead=P._head
    @lru_cache(maxsize=100)
    def artpart(n,k):
        img,pivot=oldpart(n,k)
        return (_glove(img,k) if k.startswith('hand-') else img),pivot
    @lru_cache(maxsize=35)
    def fields(n,k,flip,pr):
        src=P.R.part_img(n,k) if k.startswith('head') else artpart(n,k)[0]
        return _field(src,n,k,flip,pr)
    @lru_cache(maxsize=125)
    def litpart(n,k,flip,pr):
        img,pivot=artpart(n,k);return _apply(img,fields(n,k,flip,pr)),pivot
    @lru_cache(maxsize=24)
    def ocular(n,e,flip,pr):return _eye_fields(P.R.part_img(n,'head-'+e),n,e,flip,pr)
    @lru_cache(maxsize=42)
    def lithead(n,e,gx,gy,b,m,flip,pr):
        img=oldhead(n,e,gx,gy,b,m)
        lit=_apply(img,fields(n,'head-'+e,flip,pr))
        return _eye_glaze(lit,img,n,e,gx,gy,b,pr,flip,ocular(n,e,flip,pr),P._eye_parts(n,e)[1] if e in ('neutral','shocked') else ())
    @lru_cache(maxsize=200)
    def xp(n,k,sc,ang,flip,pr):
        img,pivot=litpart(n,k,flip,pr);return P._warp(img,pivot,sc,ang,flip)
    @lru_cache(maxsize=42)
    def xh(n,e,gx,gy,b,m,sc,ang,flip,pr,turn):
        img=lithead(n,e,gx,gy,b,m,flip,pr)
        if turn: img=img.transform(img.size,Image.Transform.MESH,_show_mesh(*img.size,turn),Image.Resampling.BICUBIC)
        return P._warp(img,P.R.PARTS[n,'head-'+e]['pivot_px'],sc,ang,flip)
    P._xhead=lambda n,e,gx,gy,b,m,sc,ang,flip:xh(n,e,gx,gy,b,m,sc,ang,flip,P._phase2_light,getattr(P,'_phase2_turn',0)*(-1 if flip else 1))
    P._xpart=lambda n,k,sc,ang,flip:xp(n,k,sc,ang,flip,P._phase2_light)
    original_draw=P.draw_actor
    def draw(frame,name,x,ground,h,pose=None,flip=False):
        prev=getattr(P,'_phase2_turn',0)
        P._phase2_turn=round(max(-1.,min(1.,float(pose.turn if pose else 0)))*12)
        try:return original_draw(frame,name,x,ground,h,pose,flip=flip)
        finally:P._phase2_turn=prev
    P.draw_actor=draw
    P._phase2_get_material=lambda n,k,flip=False:lithead(n,k.removeprefix('head-'),0,0,0,0,flip,P._phase2_light) if k.startswith('head-') else litpart(n,k,flip,P._phase2_light)[0]
    return P
def set_light(P,preset):
    """Set next shot's lighting setup without destroying material caches."""
    if preset not in PRESETS:raise ValueError(preset)
    P._phase2_light=preset
