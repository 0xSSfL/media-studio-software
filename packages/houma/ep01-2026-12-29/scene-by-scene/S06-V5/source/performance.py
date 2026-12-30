"""Performance pass for the Houma handoff. Uses artist-authored, unmodified cast art.

Set HOUMA_SOURCE to the handoff **directory** (or point it at houma-excellence).
Screen-space targets are absolute. Pose.shift and Pose.squat use fractions of the
actor's height. Rotation signs are CLOCKWISE, regardless of which way he faces.
draw_actor() returns the actual reachable hands, not the requested targets.
"""
from dataclasses import dataclass, field
from functools import lru_cache
import math, os, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

_HERE=Path(__file__).resolve().parent
def _cast_root():
    locs=[]
    if os.environ.get('HOUMA_SOURCE'): locs.append(Path(os.environ['HOUMA_SOURCE']))
    locs += [_HERE, _HERE.parent, _HERE.parent/'houma-excellence']
    for root in locs:
        for extra in ('','code/content-production/houma-excellence','houma-excellence'):
            q=root/extra
            if (q/'production/renderer.py').is_file(): return q
    raise FileNotFoundError('Set HOUMA_SOURCE to the handoff directory containing code/content-production.')
CAST=_cast_root()
# Private module name: never replace the director's renderer or global image cache.
import importlib.util
_mod=importlib.util.spec_from_file_location('_houma_perf_base',CAST/'production/renderer.py')
R=importlib.util.module_from_spec(_mod); _mod.loader.exec_module(R)

@dataclass
class Pose:
    expr:str='neutral'
    gaze:tuple=(0.,0.)
    blink:float=0.
    head:float=0.       # neck pivot: independent head tilt
    turn:float=0.       # small yaw, screen space
    lean:float=0.       # hip pivot
    shift:float=0.      # pelvis weight offset
    squat:float=0.      # pelvis lowers, both feet stay planted
    mouth:float=0.      # neutral dialogue only, 0 = authored closed art
    hands:dict=field(default_factory=dict)  # screen wrist target
    grips:dict=field(default_factory=dict)  # screen palm contact target
    wrist:dict=field(default_factory=dict)  # optional explicit screen rotation
    kinds:dict=field(default_factory=dict)  # 'open', 'fist', 'grip'
    feet:dict=field(default_factory=dict)   # optional screen ankle overrides
    elbows:dict=field(default_factory=dict) # optional screen-space pole vector
    knees:dict=field(default_factory=dict)  # optional knee pole; same facing for single-knee reaches
    hip_roll:float|None=None   # explicit pelvic roll; normal acting retains original lean

def _v(v): return np.asarray(v,dtype=float)
def _rot(v,deg):
    a=math.radians(deg); c,s=math.cos(a),math.sin(a); x,y=v
    return np.array((c*x-s*y,s*x+c*y))
def _xy(pt): return (float(pt[0]),float(pt[1]))
def _clamp(x,a,b):return max(a,min(b,x))
def _diff(v0,v1):return (math.degrees(math.atan2(v1[1],v1[0])-math.atan2(v0[1],v0[0]))+180)%360-180

@lru_cache(maxsize=440)
def _part(n,k):
    p=R.PARTS[n,k]; im=R.part_img(n,k)
    if k=='torso':
        # The stock extractor considers pale outer parts of Amin's striped tee
        # background. Build only the missing strip-edge pixels from the approved
        # registered full-front artwork, inside the convex garment silhouette.
        # No generated clothing, pattern, costume substitution or extra decor.
        from scipy.spatial import ConvexHull
        from scipy.ndimage import binary_erosion, distance_transform_edt
        arr=np.asarray(im).copy(); original=arr[:,:,3]>100
        yy,xx=np.nonzero(original&~binary_erosion(original))
        verts=np.column_stack((xx,yy)); pts=verts[ConvexHull(verts).vertices].tolist()
        hullimg=Image.new('L',im.size);ImageDraw.Draw(hullimg).polygon([tuple(v) for v in pts],fill=255)
        hull=np.asarray(hullimg)>0
        if n=='amin':
            neck=R.MAN['characters'][n]['front']['neck']; pv=p['pivot_px']; ox,oy=round(neck[0]-pv[0]),round(neck[1]-pv[1])
            source=np.asarray(R.part_img(n,'full-front').crop((ox,oy,ox+im.width,oy+im.height)))
            add=hull&~original
            for ch in range(3):arr[:,:,ch][add]=source[:,:,ch][add]
            arr[:,:,3][add]=255
        # Keep original seams for other costumes; a thin, cast-colored outer
        # silhouette connects them to the heavily outlined heads and tiny limbs.
        shape=(arr[:,:,3]>90); edge=np.clip(3.0-distance_transform_edt(shape),0,1)*shape
        ink=np.array([66,36,22])[None,None,:]
        arr[:,:,:3]=np.uint8(arr[:,:,:3]*(1-edge[:,:,None])+edge[:,:,None]*ink)
        im=Image.fromarray(arr)
    if k.startswith('hand-'):
        # Small crop-edge fragments do not belong to the hand. Preserve the
        # two large painted islands which intentionally form a gripping slot.
        from scipy.ndimage import label as _label
        a=np.asarray(im).copy()
        if k.endswith('-grip'):
            # The delivered grip erased a rectangular band ACROSS THE WHOLE PALM
            # (15-17 pixels); it detached the fingers. Reuse the matching approved
            # open hand for a connected thumb web, keeping the original grip anchor
            # visibly open. No invented fingers; silhouette and cuff pivot untouched.
            op=np.asarray(R.part_img(n,k[:-4]+'open')); hh,ww=a.shape[:2]
            yy,xx=np.ogrid[:hh,:ww]; gx,gy=p['grip_point_px']
            distal=(xx-gx)*(1 if '-right-' in k else -1)
            cutoff=-.18*ww
            half=np.clip((distal-cutoff)*.58,.0,ww*.077)
            distance=np.abs(yy-gy-.09*distal)
            slit=np.clip(half+.5-distance,0.,1.)*(distal>cutoff)
            band=(a[:,:,3]<op[:,:,3])&(np.abs(yy-gy)<ww*.28)
            restored=np.uint8(op[:,:,3]*(1-slit))
            idx=band&(restored>a[:,:,3]);a[:,:,:3][idx]=op[:,:,:3][idx];a[:,:,3][idx]=restored[idx]
        labs,_=_label(a[:,:,3]>0);sizes=np.bincount(labs.ravel());sizes[0]=0
        allowed=np.where(sizes>=max(5,sizes.max()*.023))[0];a[:,:,3]*=np.isin(labs,allowed)
        im=Image.fromarray(a)
    if k.endswith(('-lower','-upper')):
        side=k.split('-')[1]; upper=k.endswith('-upper'); arm=k.startswith('arm')
        seq=('shoulder','elbow','wrist') if arm else ('hip','knee','ankle')
        al,bl=seq[0:2] if upper else seq[1:3]
        joints=R.attach(n);a=_v(p['pivot_px']);v=_v(joints[bl+'_'+side])-joints[al+'_'+side]
        arr=np.asarray(im).copy();yy,xx=np.ogrid[:arr.shape[0],:arr.shape[1]]
        dx=xx-a[0];dy=yy-a[1]; t=np.clip((dx*v[0]+dy*v[1])/max(1,float(np.dot(v,v))),0,1)
        dist=np.hypot(dx-t*v[0],dy-t*v[1])
        # Both UPPER *and* lower sheets were cut with a piece of a neighboring
        # segment still attached. Keep bone endpoint discs, remove foreign toes.
        radius=15 if arm else 14
        arr[:,:,3]=np.minimum(arr[:,:,3],np.uint8(np.clip(radius+1-dist,0,1)*255))
        im=Image.fromarray(arr)
    return im,p['pivot_px']

# Crop first; do not allocate an empty frame-sized rotation buffer for every joint.
# Bound the cache by sprite count and never key on Python object ids of short-lived frames.
def _warp(im,pivot,s,ang,flip):
    box=im.getbbox()
    if not box:return Image.new('RGBA',(1,1)),(0.,0.)
    x0,y0,x1,y1=box; img=im.crop(box); px,py=pivot[0]-x0,pivot[1]-y0
    if flip:
        img=img.transpose(Image.Transpose.FLIP_LEFT_RIGHT);px=img.width-px
    rad=math.radians(ang); c,si=math.cos(rad),math.sin(rad)
    cs,ss=c*s,si*s; corners=[(cs*(xx-px)-ss*(yy-py),ss*(xx-px)+cs*(yy-py)) for xx in (0,img.width) for yy in (0,img.height)]
    lx=math.floor(min(x for x,y in corners))-1; tx=math.ceil(max(x for x,y in corners))+1
    ly=math.floor(min(y for x,y in corners))-1; ty=math.ceil(max(y for x,y in corners))+1
    inv=(c/s,si/s,(c*lx+si*ly)/s+px,-si/s,c/s,(-si*lx+c*ly)/s+py)
    tile=img.transform((max(1,tx-lx),max(1,ty-ly)),Image.Transform.AFFINE,inv,Image.Resampling.BICUBIC)
    return tile,(lx,ly)
@lru_cache(maxsize=160)
def _xpart(n,k,s,a,f):
    im,pivot=_part(n,k);return _warp(im,pivot,s,a,f)
def _place(frame,sp,pos):
    im,(dx,dy)=sp; frame.alpha_composite(im,(round(pos[0]+dx),round(pos[1]+dy)))
def _p(frame,n,k,pt,s,a,f): _place(frame,_xpart(n,k,round(s,4),round(a,1),f),pt)

# Source-specific face maps in ORIGINAL expression-canvas pixels. Coordinates are
# not regenerated art. Connected pupil components are moved, never outline/brows,
# beard, glasses or mouth. Only neutral and shocked have detached mobile pupils.
_EYES={'amin':((.508,.592),(.724,.587)),'souad':((.493,.506),(.690,.501)),
       'hassan':((.505,.591),(.714,.589)),'taher':((.362,.494),(.628,.497))}
_SHOCK={'amin':((.492,.539),(.716,.529)),'souad':((.449,.46),(.664,.457)),
        'hassan':((.463,.541),(.687,.529)),'taher':((.377,.496),(.627,.497))}
_ORAL={'amin':(305,392),'souad':(302,379),'hassan':(290,418),'taher':(251,361)}

@lru_cache(maxsize=10)
def _eye_parts(n,e):
    import scipy.ndimage as ndi
    im=R.part_img(n,'head-'+e); a=np.asarray(im); hh,ww=a.shape[:2]
    clean=im.copy(); units=[]
    for ex,ey in (_EYES if e=='neutral' else _SHOCK)[n]:
        cx,cy=round(ex*ww),round(ey*hh); r=32
        box=(cx-r,cy-r,cx+r+1,cy+r+1); crop=np.asarray(im.crop(box))
        m=(crop[:,:,3]>90)&(crop[:,:,:3].max(2)<171)&(crop[:,:,0]<145)
        lab,nu=ndi.label(m); ctr=np.array((r,r)); best=None
        for k,sl in enumerate(ndi.find_objects(lab),1):
            if sl is None:continue
            ys,xs=np.where(lab==k); h,w=np.ptp(ys)+1,np.ptp(xs)+1
            if len(xs)<20 or w>42 or h>51 or w/h<.34:continue
            dist=(xs.mean()-r)**2+(ys.mean()-r)**2
            if best is None or dist<best[0]:best=dist,k
        if best is None: continue
        core=(lab==best[1]); core=ndi.binary_fill_holes(core); pad=ndi.binary_dilation(core,iterations=2)
        ys,xs=np.where(pad); x0,x1=max(0,int(xs.min())-1),min(pad.shape[1],int(xs.max())+2);y0,y1=max(0,int(ys.min())-1),min(pad.shape[0],int(ys.max())+2)
        b=(box[0]+x0,box[1]+y0,box[0]+x1,box[1]+y1);mask=Image.fromarray(np.uint8(pad[y0:y1,x0:x1]*255)).filter(ImageFilter.GaussianBlur(.55))
        pupil=im.crop(b).copy();pupil.putalpha(mask)
        # Fill from the ring immediately around the pupil, not from head-base:
        # this retains tinted glasses and bright whites from this exact head.
        ring=ndi.binary_dilation(pad,iterations=4)&~pad
        ringvals=crop[:,:,:3][ring]; color=tuple(np.median(ringvals,axis=0).astype('uint8').tolist())+(255,)
        clean.paste(color,b,mask)
        units.append((pupil,b,((b[0]+b[2])*.5,(b[1]+b[3])*.5),color))
    return clean,units

@lru_cache(maxsize=6)
def _speech_shape(n):
    import scipy.ndimage as ndi
    im=R.part_img(n,'mouth-shocked');a=np.asarray(im); lab,nu=ndi.label(a[:,:,3]>30)
    sizes=np.bincount(lab.ravel());sizes[0]=0;label=int(sizes.argmax())
    ys,xs=np.where(lab==label);b=(xs.min(),ys.min(),xs.max()+1,ys.max()+1)
    fg=im.crop(b).copy(); mask=np.asarray(fg)[:,:,3]*np.asarray(lab[b[1]:b[3],b[0]:b[2]]==label,dtype=np.uint8)
    fg.putalpha(Image.fromarray(mask));return fg

@lru_cache(maxsize=34)
def _head(n,e,gx,gy,blink,mouth):
    im=R.part_img(n,'head-'+e)
    if e in ('neutral','shocked') and (gx or gy or (blink and e=='neutral') or (n=='amin' and e=='neutral')):
        clean,units=_eye_parts(n,e); im=clean.copy()
        for pupil,b,ctr,color in units:
            if n=='amin' and e=='neutral':
                # The approved neutral pupil is only 13 source pixels across,
                # invisible at a mobile-wide 1:16 downsample. Optical correction:
                # same pupil ink and same centre, 1.48x, even while neutral/idle.
                pw,ph=pupil.size; zw,zh=round(pw*1.48),round(ph*1.48)
                pupil=pupil.resize((zw,zh),Image.Resampling.LANCZOS)
                b=(round(ctr[0]-zw*.5),round(ctr[1]-zh*.5),round(ctr[0]+zw*.5),round(ctr[1]+zh*.5))
            dx=round(gx*.9);dy=round(gy*.75)
            # A neutral blink compresses just the eye onto its centre, then a
            # curved lid is drawn. Shock eyes include a large white sclera:
            # leave them open for this held expression rather than erasing it.
            if e=='neutral' and blink:
                factor=max(.08,1-blink*.125);nh=max(2,round(pupil.height*factor))
                small=pupil.resize((pupil.width,nh), Image.Resampling.LANCZOS)
                if blink<7:im.alpha_composite(small,(b[0]+dx,b[1]+dy+(pupil.height-nh)//2))
                if blink>=6:
                    w=max(8,pupil.width*.62);x,y=ctr
                    d=ImageDraw.Draw(im);d.arc((x-w+dx,y-7+dy,x+w+dx,y+3+dy),12,168,fill=(64,35,23,255),width=max(3,round(w*.23)))
            else: im.alpha_composite(pupil,(b[0]+dx,b[1]+dy))
    if mouth and e=='neutral':
        if im is R.part_img(n,'head-'+e):im=im.copy()
        oral=_speech_shape(n);w=round(64+mouth*2);h=max(3,round(mouth*5.2))
        oral=oral.resize((w,h),Image.Resampling.LANCZOS)
        x,y=_ORAL[n];im.alpha_composite(oral,(round(x-w/2),round(y-h*.37)))
    return im

@lru_cache(maxsize=30)
def _xhead(n,e,gx,gy,b,mouth,sc,ang,flip):
    im=_head(n,e,gx,gy,b,mouth);pv=R.PARTS[n,'head-'+e]['pivot_px']
    return _warp(im,pv,sc,ang,flip)

def draw_actor(frame,name,x,ground,h,pose=None,flip=False):
    """Draw into RGBA PIL frame; no auto-bobbing/blinking, lighting or shadow.
    Caller chooses timing. Name: amin, souad, hassan, taher. Dimensional arguments
    are arbitrary frame pixels, independent of aspect ratio or rendering scale.
    """
    p=pose if pose is not None else Pose(); n=name; rot=float(p.lean)
    at=R.attach(n);gl=R.ground_local(n);s=h/gl; sign=-1 if flip else 1
    neck=_v(R.MAN['characters'][n]['front']['neck']); orig=_v((x,ground))
    def ref(a): return orig+_v(((a[0]-neck[0])*sign,(a[1]-gl)))*s
    base=(ref(at['hip_left'])+ref(at['hip_right']))*.5
    pelvis=base+_v((p.shift*h,p.squat*h))
    def swung(a):return pelvis+_rot(ref(a)-base,rot)
    def rv(k): return _v(at[k])
    limbs={};feet={};wr={};palm={};hand_draw={}
    near='left' if not flip else 'right';far='right' if not flip else 'left'
    for side in (far,near):
        out=sign*(-1 if side=='left' else 1)
        for kind,abc in [('leg',('hip','knee','ankle')),('arm',('shoulder','elbow','wrist'))]:
            k0,k1,k2=(f'{l}_{side}' for l in abc); l1=np.linalg.norm(rv(k1)-rv(k0))*s; l2=np.linalg.norm(rv(k2)-rv(k1))*s
            isleg=kind=='leg';a=(pelvis+_rot(ref(at[k0])-base,p.hip_roll) if isleg and p.hip_roll is not None else swung(at[k0]))
            if isleg:
                goal=_v(p.feet.get(side, ref(at[k2])))
                pole=p.knees.get(side,(out,.15))
            else:
                target=p.hands.get(side);kindhand=p.kinds.get(side,'grip' if side in p.grips else 'open')
                hp=R.PARTS[n,'hand-'+side+'-'+kindhand]; gp=_v(hp.get('grip_point_px',hp['pivot_px']))-_v(hp['pivot_px'])
                gp[0]*=sign
                # An explicit target for a palm means the hand's art contact, not its wrist.
                # Choose its orientation before solving; residual reach error remains measurable.
                wa=p.wrist.get(side,None)
                if side in p.grips:wa=float(wa if wa is not None else 0)
                goal=(_v(p.grips[side])-_rot(gp*s,wa)) if side in p.grips else (_v(target) if target is not None else swung(at[k2]))
                pole=p.elbows.get(side,(out*.7,.9))
            if np.linalg.norm(goal-a)<1e-7:goal=a+_v((.01,1))
            mid,tip=R.ik(a,goal,l1,l2,pole=pole)
            upper=_diff((rv(k1)-rv(k0))*_v((sign,1)),mid-a); lower=_diff((rv(k2)-rv(k1))*_v((sign,1)),tip-mid)
            limbs[(kind,side)]=(a,mid,tip,upper,lower)
            if isleg:feet[side]=_xy(tip)
            else:
                wa=float(wa if wa is not None else lower*.72)
                wr[side]=_xy(tip);palm[side]=_xy(tip+_rot(gp*s,wa))
                hand_draw[side]=(n,'hand-'+side+'-'+kindhand,tip,s,wa,flip)
    def leg(side):
        a,b,c,a1,a2=limbs['leg',side]
        inward=sign*(1 if side=='left' else -1)
        # In the approved separated sheets the upper leg starts below the hip:
        # connect its proximal segment underneath the torso before adding art.
        inner=swung(at['hip_'+side])+_rot((inward*.022*h,-.052*h),rot)
        along=(b-a)/max(.01,np.linalg.norm(b-a))
        ImageDraw.Draw(frame).line([tuple(inner),tuple(a),tuple(a+along*min(.033*h,np.linalg.norm(b-a)))],fill=(65,36,21,255),width=max(2,round(s*14)),joint='curve')
        _p(frame,n,f'leg-{side}-upper',a,s,a1,flip);_p(frame,n,f'leg-{side}-lower',b,s,a2,flip)
        _p(frame,n,f'foot-{side}',c,s,0,flip)
    def arm(side):
        a,b,c,a1,a2=limbs['arm',side]
        _p(frame,n,f'arm-{side}-upper',a,s,a1,flip);_p(frame,n,f'arm-{side}-lower',b,s,a2,flip);_p(frame,*hand_draw[side])
    leg(far);leg(near)
    # Shoulder art ticks end at the edge of the isolated torso. Extend a narrow
    # socket beneath the torso; limbs keep their original drawing above it.
    pen=ImageDraw.Draw(frame)
    for side in (far,near):
        sh=limbs['arm',side][0]
        inward=sign*(1 if side=='left' else -1); ap=sh+_rot((inward*.055*h,.014*h),rot)
        pen.line([tuple(sh),tuple(ap)],fill=(65,36,21,255),width=max(2,round(s*10)))
    arm(far); neckp=swung(neck);_p(frame,n,'torso',neckp,s,rot,flip);arm(near)
    turn=_clamp(p.turn,-1,1);hp=neckp+_rot((h*.013*turn,0),rot)
    angle=rot+float(p.head)
    gx,gy=(p.gaze,0) if isinstance(p.gaze,(float,int)) else p.gaze
    e=p.expr if (n,'head-'+p.expr) in R.PARTS else 'neutral'
    _place(frame,_xhead(n,e,round(_clamp(gx*sign,-1,1)*12),round(_clamp(gy,-1,1)*9),round(_clamp(p.blink,0,1)*8),round(_clamp(p.mouth,0,1)*8),round(s,4),round(angle,1),flip),hp)
    def restamp(dst,side):_p(dst,*hand_draw[side])
    def restamp_arm(dst,side):
        a,b,c,a1,a2=limbs['arm',side]
        _p(dst,n,f'arm-{side}-upper',a,s,a1,flip)
        _p(dst,n,f'arm-{side}-lower',b,s,a2,flip)
        _p(dst,*hand_draw[side])
    return {'grips':palm,'wrists':wr,'ankles':feet,'neck':_xy(neckp),
            'shoulders':{z:_xy(limbs['arm',z][0]) for z in (far,near)},
            'hips':{z:_xy(limbs['leg',z][0]) for z in (far,near)},
            'knees':{z:_xy(limbs['leg',z][1]) for z in (far,near)},
            'restamp':restamp,'restamp_arm':restamp_arm}

def floor_reach(name,x,ground,h,contact,amount=1.,flip=True,pose=None,*,approach=1.,
                stage_x=True):
    """Stage a readable ONE-KNEE side lunge, not a parallel zigzag squat.
    Returns (screen_x, Pose). x is the standing blocking; contact is the real
    screen prop position, commonly 0–0.15 actor heights above this foot-plane.
    approach=1 stages the feet .31h behind the wedge, amount=1 reaches.
    For a locked-off shot set approach to 1 on the cut (or author a prior step);
    do not tween a planted actor across the floor. Pass stage_x=False if
    original x is already blocked .24–.35h from contact.
    Art-right is always the inward hand when an actor faces another actor/prop
    by using flip to reverse the approved artwork. The prop is never repositioned
    by this helper. Inspect returned draw_actor['grips'] for reachability.
    """
    from dataclasses import replace
    src=pose or Pose();d=-1. if flip else 1.
    u=_clamp(amount,0.,1.);step=_clamp(approach,0.,1.)
    # Assumes production's Amin/Souad/Hassan/Taher cast proportions; tested
    # near-floor reach below for Amin. Long-/short-limbed others need proof.
    cx=contact[0]-d*.315*h if stage_x else x
    x=x+(cx-x)*step
    def ref(k):
        a=R.attach(name)[k];m=R.MAN['characters'][name]['front'];gl=m['ground_y'];s=h/gl
        return np.array((x+(-1 if flip else 1)*(a[0]-m['neck'][0])*s,ground+(a[1]-gl)*s))
    hips0=np.mean([ref('hip_'+side)[1] for side in ('left','right')])
    desiredhip=.13 if name=='amin' else max(.05,(ground-hips0)/h*.5)
    squat=max(0,(ground-hips0)/h-desiredhip)*u+src.squat*(1-u)
    # Spread the soles in the silhouette: forward ankle under the lifted/front
    # knee, rear ankle behind the low/rear knee. Both soles stay horizontal.
    ank={}
    for side,delta in (('right',.19*d),('left',-.16*d)):
        a=ref('ankle_'+side);ank[side]=(float(a[0]+(x+delta*h-a[0])*step),float(a[1]))
    rest=ref('wrist_right');palm=np.array(contact)
    grips=dict(src.grips);grips['right']=_xy(rest+(palm-rest)*u)
    return x,replace(src,squat=squat,lean=src.lean*(1-u)+(d*39)*u,
                     head=src.head*(1-u)-(d*22)*u,hip_roll=d*5*u,
                     shift=src.shift*(1-u)+d*.018*u,turn=src.turn*(1-u)+d*.35*u,
                     gaze=(d*.55,.95),feet=ank,knees={'right':(d,-.2),'left':(d,.85)},
                     grips=grips,kinds={**src.kinds,'right':'grip'},wrist={**src.wrist,'right':-d*12})
