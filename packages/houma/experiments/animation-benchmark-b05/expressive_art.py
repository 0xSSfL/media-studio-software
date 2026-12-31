"""Benchmark-only original articulated sleeve/hand skin, preserving approved rig geometry.

No source mutation: only the rendering callback is wrapped for this test.
Capsules are computed from registered bone vector, tapered and shaded in local
bone space; returned pivot stays at exact bone origin. Hand pivot and grip offset
are retained, so existing IK solves against the same real contact anchor.
"""
import functools,math
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt
def install(F,O):
    P,S=F.P,F.S; original=P._part; original_xhead=P._xhead
    @functools.lru_cache(maxsize=100)
    def make(n,k):
        if n not in ('asma','hiba','amina'):return original(n,k)
        ink=(73,37,31)
        parts=k.split('-')
        if parts[0] in ('arm','leg') and len(parts)==3:
            kind,side,half=parts; arm=kind=='arm'
            j=P.R.attach(n);seq=('shoulder','elbow','wrist') if arm else ('hip','knee','ankle')
            q=0 if half=='upper' else 1
            v=np.asarray(j[seq[q+1]+'_'+side])-np.asarray(j[seq[q]+'_'+side]);length=np.linalg.norm(v)
            r0,r1=((32,25) if q==0 else (26,19)) if arm else ((30,24) if q==0 else (24,18))
            # Same joint centers; sleeve has volume, tapered joint continuity and warm cel shading.
            pad=42; lo=np.floor(np.minimum(v,0)).astype(int)-pad; hi=np.ceil(np.maximum(v,0)).astype(int)+pad
            w,h=hi-lo+1;p=-lo
            yy,xx=np.mgrid[0:h,0:w];dx=xx-p[0];dy=yy-p[1]
            u=np.clip((dx*v[0]+dy*v[1])/(length*length),0,1)
            dist=np.hypot(dx-u*v[0],dy-u*v[1]);rad=r0+(r1-r0)*u
            alpha=np.clip(rad+.6-dist,0,1)
            mask=alpha>0;inner=np.clip((rad-dist-4)/2,0,1)
            qcol=S.LOOKS[n];c=np.array(qcol['cloth'][:3] if arm else qcol['shade'][:3]);hi_c=np.array(qcol['hi'][:3])
            sidevalue=np.clip((dx*(-v[1]/length)+dy*(v[0]/length))/rad,-1,1)
            # Soft cel profile, dark edge and one side-lit fabric highlight.
            light=np.clip((sidevalue+.45)*.34,0,.33)[...,None]
            fill=c*(1-light)+hi_c*light
            fill*=np.clip(.92+.12*np.cos(u*math.pi),.82,1.05)[...,None]
            rgb=np.uint8(np.clip(np.array(ink)*(1-inner[...,None])+fill*inner[...,None],0,255))
            a=np.dstack((rgb,np.uint8(alpha*255)))
            return Image.fromarray(a,'RGBA'),tuple(p)
        if parts[0]=='hand' and len(parts)==3 and parts[2] in ('open','grip'):
            _,side,shape=parts;p=P.R.PARTS[n,k];oldpv=np.asarray(p['pivot_px']);gr=np.asarray(p['grip_point_px'])-oldpv
            # Draw original stylized palm and connected fingers, keep anchor unchanged.
            pv=(45,22);gx,gy=np.array(pv)+gr
            z=Image.new('RGBA',(92,121));d=ImageDraw.Draw(z)
            skin=S.SKIN[:3];dark=(199,121,73);light=(255,202,133);ink=(73,37,31)
            # Local wrist at top, fingers down; left/right thumb silhouettes mirror.
            d.rounded_rectangle((32,6,58,48),radius=11,fill=dark,outline=ink,width=4)
            d.rounded_rectangle((20,23,72,83),radius=22,fill=skin,outline=ink,width=4)
            if shape=='open':
                for x,yy in [(24,95),(36,107),(48,110),(60,98)]:
                    d.rounded_rectangle((x,61,x+14,yy),radius=7,fill=skin,outline=ink,width=3)
                d.rounded_rectangle((21,36,71,77),radius=19,fill=skin)
                thumb=7 if side=='left' else 65
                d.rounded_rectangle((thumb,39,thumb+20,73),radius=9,fill=skin,outline=ink,width=3)
                d.line((28,41,34,33),fill=light,width=4)
            else:
                d.rounded_rectangle((24,59,68,96),radius=17,fill=skin,outline=ink,width=4)
                for x in (34,45,56):d.line((x,70,x,87),fill=dark,width=3)
                thumb=10 if side=='left' else 64
                d.rounded_rectangle((thumb,39,thumb+19,73),radius=9,fill=skin,outline=ink,width=3)
            return z,pv
        return original(n,k)
    P._part=make;P._xpart.cache_clear()
    # Small proportion revision, original expressions and face drawing untouched.
    P._xhead=lambda n,e,gx,gy,b,m,s,a,f:original_xhead(n,e,gx,gy,b,m,s*(.88 if n in ('asma','hiba','amina') else 1),a,f)
    return make
