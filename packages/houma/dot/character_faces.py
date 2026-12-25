"""New acting plates for Houma. Draws only inside native face registration.

Call mount(P) *before* character_look.install(P). No disks or original assets
are modified. New expression names: 'tracking', 'deadpan', 'sheepish', 'wince'.
They use asymmetric eye aperture, hand-inked tapered brows and a pupil-tracked
neutral/sidelong gaze rather than rotating a shocked sticker. Taher retains his
original glasses: custom eyes are drawn inside the lenses only.
"""
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as nd
EXPRESSIONS=('tracking','deadpan','sheepish','wince')
def _bez(a,b,c,d,N=38):
    t=np.linspace(0,1,N)[:,None];return (1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d
def _points(a,b,c,d):
    return _bez(*[np.asarray(z,float) for z in (a,b,c,d)])
def _fill(d,pts,col):
    d.polygon([tuple(z) for z in pts],fill=col)
def _stroke(d,pts,width,col):
    # Screen-inked tapered brush (local warp later means it turns with the face).
    pts=np.array(pts);v=np.gradient(pts,axis=0);length=np.linalg.norm(v,axis=1).clip(.0001,None)
    normals=np.c_[-v[:,1]/length,v[:,0]/length];u=np.linspace(0,1,len(pts))
    vals=(.14+.86*np.sin(np.pi*u)**.61)*width*.5
    _fill(d,np.vstack([pts+normals*vals[:,None],(pts-normals*vals[:,None])[::-1]]),col)
def mount(P):
    if getattr(P,'_character_faces_mounted',False):return P
    if hasattr(P,'_phase2_light'):
        raise ValueError('Mount custom expressions before installing the material renderer.')
    orig_part=P.R.part_img; original_head=P._head
    names=('amin','hassan','souad','taher');ink=(61,33,26,255)
    @lru_cache(maxsize=4)
    def faceclean(n):
        src=orig_part(n,'head-neutral').convert('RGBA');a=np.array(src);H,W=a.shape[:2]
        rgb=a[:,:,:3].astype(float);r,g,b=rgb.transpose(2,0,1);yy,xx=np.mgrid[:H,:W];clean=np.zeros((H,W),bool)
        pupils=P._eye_parts(n,'neutral')[1];centers=[pt[2] for pt in pupils]
        if len(centers)!=2: centers=[(W*u,H*v) for u,v in P._EYES[n]]
        def add(cx,cy,rx,ry):
            zone=((xx-cx)/rx)**2+((yy-cy)/ry)**2<1
            elig=(r<180)&(g<126)&(b<98)&(a[:,:,3]>190)&zone
            nonlocal clean;clean|=elig
        # Only erase the neutral pupil/brow islands, not a rectangular portion
        # of the cap, head, scarf, spectacles, or rim. Hassan's moustache lives
        # above his flat mouth and is explicitly kept.
        for i,(cx,cy) in enumerate(centers):
            add(cx,cy,.059*W,.054*H)
        if n!='taher':
            # Registered eyebrows can be surprisingly far from the corresponding
            # pupils, especially Amin's tilted cap pose. Select whole original
            # ink islands by shape and position; partial ellipse erasure left a
            # spurious *third* brow in the earlier visual proof.
            lab,count=nd.label((r<175)&(g<123)&(b<88)&(a[:,:,3]>190)); boxes=nd.find_objects(lab)
            for i,box in enumerate(boxes,1):
                if not box:continue
                ys,xs=box;bw,bh=xs.stop-xs.start,ys.stop-ys.start
                if not (.085*W<bw<.23*W and .011*H<bh<.085*H):continue
                cx=(xs.start+xs.stop)/2;cy=(ys.start+ys.stop)/2
                if any(abs(cx-ex)<.13*W and .105*H<ey-cy<.345*H for ex,ey in centers):
                    clean |= lab==i
        mx,my=P._ORAL[n]
        add(mx,my,W*.091,H*(.016 if n=='hassan' else .026))
        clean=nd.binary_dilation(clean,iterations=2)
        valid=(r>171)&(r>g*1.035)&(g>b*1.14)&(g>111)&(a[:,:,3]>230)&~clean
        _,inds=nd.distance_transform_edt(~valid,return_indices=True);a[clean,:3]=a[inds[0][clean],inds[1][clean],:3]
        return Image.fromarray(a),centers,(mx,my)
    @lru_cache(maxsize=50)
    def expression(n,e,gx,gy,blink,mouth):
        base,centers,mc=faceclean(n);out=base.copy();W,H=out.size
        d=ImageDraw.Draw(out);t=min(1.,blink/8); closed=t>=.96
        for j,(cx,cy) in enumerate(centers):
            side=-1 if j==0 else 1
            # Upper eyelid observation and asymmetric whites vary by dramatic
            # action. Their overall scale sits between the flat original neutral
            # dot and the broad shock pose; margins fit the authorised lenses.
            wid=W*(.15 if n!='taher' else .122)
            if e=='tracking': ht=H*(.116 if j==0 else .09);slant=-.11;gxd=.03;gyd=-.19; brow=(-.76 if j==0 else -.40)
            elif e=='deadpan':ht=H*(.053 if j==0 else .044);slant=.095;gxd=.20;gyd=-.035;brow=(-.31 if j==0 else -.14)
            elif e=='sheepish':ht=H*(.09 if j==0 else .077);slant=.16;gxd=-.18;gyd=.065;brow=(-.78 if j==0 else -.48)
            else:ht=H*.026;slant=.21;gxd=0;gyd=0;brow=.23
            if n=='taher':ht*=.75
            tilt=slant*wid*side
            if closed or e=='wince':
                f=_points((cx-wid*.5,cy-tilt*.31),(cx-wid*.12,cy+H*.032-tilt*.12),(cx+wid*.23,cy+H*.028+tilt*.12),(cx+wid*.50,cy+tilt*.31))
                _stroke(d,f,W*.010,ink)
            else:
                hh=ht*max(.10,1-.92*t);y0=cy+.14*t*ht; capy=(.22 if e=='deadpan' else .44)*hh
                a0=(cx-wid*.5,y0-tilt*.42);e0=(cx+wid*.5,y0+tilt*.42)
                top=_points(a0,(cx-wid*.37,y0-capy-tilt*.27),(cx+wid*.4,y0-capy+tilt*.22),e0)
                lower=_points(e0,(cx+wid*.41,y0+hh*.82+tilt*.27),(cx-wid*.32,y0+hh*.8-tilt*.25),a0)
                ocular=Image.new('L',out.size);od=ImageDraw.Draw(ocular);_fill(od,np.vstack((top,lower)),255)
                white=(255,251,234,255);out.paste(white,(0,0,W,H),ocular)
                pd=Image.new('RGBA',out.size);pp=ImageDraw.Draw(pd)
                px=cx+wid*np.clip(gxd+gx/12*.22,-.33,.33)
                py=y0+hh*(.24+gyd+gy/9*.17)
                rx=wid*(.091 if e=='deadpan' else .105); ry=max(2.4,min(ht*.25,rx*1.37))
                pp.ellipse((px-rx,py-ry,px+rx,py+ry),fill=ink)
                rr=max(1.2,rx*.27);xx0=px-rx*.26; yy0=py-ry*.32
                pp.ellipse((xx0-rr,yy0-rr,xx0+rr,yy0+rr),fill=(248,231,187,255))
                # Select only opaque pupil pixels inside the lens/sclera.
                mask=Image.fromarray(np.minimum(np.asarray(pd.getchannel('A')),np.asarray(ocular)))
                out.paste(pd,(0,0),mask);_stroke(d,top,W*.014,ink)
            # Spectacle frames include a character-specific eyebrow flourish:
            # preserve Taher's rather than painting over the frame.
            if n!='taher':
                bb=cy-ht*.54-H*.081 + brow*H*.043
                dx=wid*.51; sy=side*(.11 if e in ('tracking','sheepish') else -.11 if e=='wince' else .04)*wid
                q=_points((cx-dx,bb-sy),(cx-dx*.48,bb-ht*.29),(cx+dx*.46,bb-ht*.25),(cx+dx,bb+sy))
                _stroke(d,q,W*(.018 if e=='wince' else .015),ink)
        mx,my=mc
        if e=='deadpan':ar=_points((mx-W*.052,my-H*.002),(mx-W*.011,my-H*.003),(mx+W*.019,my),(mx+W*.051,my-H*.006))
        elif e=='tracking':ar=_points((mx-W*.033,my+H*.001),(mx-W*.015,my-H*.007),(mx+W*.010,my-H*.008),(mx+W*.031,my+H*.001))
        elif e=='sheepish':ar=_points((mx-W*.05,my-H*.005),(mx-W*.02,my+H*.022),(mx+W*.040,my+H*.021),(mx+W*.066,my-H*.009))
        else:ar=_points((mx-W*.057,my+H*.015),(mx-W*.04,my-H*.019),(mx+W*.025,my-H*.020),(mx+W*.048,my+H*.008))
        if mouth>1:
            # Expression-preserving graphic aperture. Values 0..8 are the
            # existing Pose.mouth contract. Speech activity is not phonemes.
            # The closed authored curve is retained during measured silence.
            strength=min(1., max(0.,mouth/8.))
            rx=W*(.032+.016*strength)
            ry=H*(.005+.019*strength)
            box=(mx-rx,my-ry,mx+rx,my+ry)
            d.ellipse(box,fill=(79,31,25,255),outline=ink,width=max(1,round(W*.005)))
            if strength>.58:
                d.ellipse((mx-rx*.62,my+ry*.12,mx+rx*.62,my+ry*.78),fill=(181,65,54,255))
        else:
            _stroke(d,ar,W*.009,ink)
        return out
    for n in names:
        for e in EXPRESSIONS:P.R.PARTS[n,'head-'+e]={**P.R.PARTS[n,'head-neutral']}
    def part(n,k):
        if k.startswith('head-') and k[5:] in EXPRESSIONS:return expression(n,k[5:],0,0,0,0)
        return orig_part(n,k)
    def head(n,e,gx,gy,blink,mouth):
        if e in EXPRESSIONS:return expression(n,e,gx,gy,blink,mouth)
        return original_head(n,e,gx,gy,blink,mouth)
    P.R.part_img=part;P._head=head;P._character_faces_mounted=True
    return P
