"""One scene-specific reverse-angle cel using the registered existing Amin head.
No alternate character or borrowed mismatched profile. Keep original cap,
silhouette, lighting, limbs, shirt, shoes and shoulder bag. The reverse-angle
shot is an editorial cut, not a dissolve between faces.
"""
from day_common import *
from PIL import ImageDraw
from functools import lru_cache
from scipy.ndimage import binary_fill_holes
from action_library import finite_depth_walk

@lru_cache(2)
def reverse_head():
    # Reuse the artwork's cap pixel-for-pixel, its exact outlined head
    # silhouette and tonal variation; only the visible rear hair/nape plane
    # is authored. The original warm painted material remains underneath.
    src=P._phase2_get_material('amin','head-tracking',False).convert('RGBA')
    raw=P.R.part_img('amin','head-neutral').convert('RGBA')
    a=np.array(src); o=np.array(raw); H,W=a.shape[:2]
    y,x=np.mgrid[:H,:W]
    r,g,b=o[:,:,:3].astype(float).transpose(2,0,1)
    skin=binary_fill_holes((r>145)&(r>g*1.05)&(g>b*1.18)&(g>90)&(o[:,:,3]>100))
    # Source skin outline includes all face ink islands. Use a smooth
    # shape within it, removing facial markings from this opposite view.
    # The rear of the head is short chestnut hair with a real nape.
    # Keep small skin nape along the lower outline, and a single ear.
    outline=skin & (y < 455+13*np.cos((x-250)/100)+3*np.sin(x*.075))
    lighting=(.90+.16*np.exp(-((x-180)/190)**2-((y-230)/210)**2)-.16*(x/W))
    # Existing shaded head contributes subdued textural detail without
    # leaking original eye/brow contrast into the rear surface.
    hair=np.stack([81*lighting+3*np.cos(x*.065+y*.013)+1.8*np.sin(x*.24+y*.05),48*lighting+2*np.cos(x*.065+y*.013)+1.2*np.sin(x*.24+y*.05),31*lighting+1.5*np.cos(x*.065+y*.013)],axis=-1)
    a[outline,:3]=np.uint8(np.clip(hair[outline],0,255))
    # Nape shading (no original features), lower fringe slightly curved.
    under=skin & ~outline
    a[under,:3]=np.uint8(np.stack([204*lighting,130*lighting,63*lighting],axis=-1)[under])
    # Cap's rear-facing visor is intentionally shown from the oblique rear
    # angle; cover the visible front closure opening with adjacent cap fabric.
    cap=(((x-233)/55)**2+((y-97)/29)**2<1)
    from scipy.ndimage import distance_transform_edt,gaussian_filter
    valid=(o[:,:,0]>125)&(o[:,:,0]>o[:,:,1]*1.6)&(o[:,:,1]<115)&(o[:,:,3]>200)&~cap
    _,inds=distance_transform_edt(~valid,return_indices=True)
    # feather sampled cap fabric over the old front strap slot
    rgb=a[:,:,:3].copy();filled=rgb[inds[0],inds[1]]
    blend=gaussian_filter(cap.astype(float),2.2)[:,:,None]
    a[:,:,:3]=np.uint8(rgb*(1-blend)+filled*blend)
    out=Image.fromarray(a);d=ImageDraw.Draw(out)
    # Ear on the visible side of the head, attached within silhouette.
    d.ellipse((422,333,468,398),fill=(198,126,66,255),outline=(63,34,21,255),width=5)
    d.arc((432,346,459,386),-80,95,fill=(121,67,34,255),width=4)
    return out

@lru_cache(64)
def rear_warp(sc,ang,flip):
    return P._warp(reverse_head(),P.R.PARTS['amin','head-neutral']['pivot_px'],sc,ang,flip)

def rear_actor(frame,cin,x,g,h,p):
    old=P._xhead
    P._xhead=lambda n,e,gx,gy,b,m,sc,ang,flip:rear_warp(sc,ang,flip) if n=='amin' else old(n,e,gx,gy,b,m,sc,ang,flip)
    try:
        return actor(frame,cin,'amin',x,g,h,p,bag_on=True,rear=True)
    finally:P._xhead=old

def narrow_anchor(n,x,g,h,k,flip=False):
    px,py=anchor(n,x,g,h,k,flip)
    return x+(px-x)*.58,py

def directional_path(n,start,end,t,a,b,stride=.17):
    return finite_depth_walk(narrow_anchor,n,start,end,t,a,b,False,1.05,stride=stride,steady=True)

def composed_path(n,start,mid,end,t,a,join,b):
    return directional_path(n,start,mid,t,a,join) if t<join else directional_path(n,mid,end,t,join,b)

def restrained_pose(n,p,x,g,h,ft,direction):
    p.feet=ft
    # The directional route narrows the visible foot separation and turns
    # the knee pole along travel, reducing the frontal straddle.
    p.knees={'left':(direction*.12,.9),'right':(direction*.12,.9)}
    if getattr(ft,'active',False):
        ft.squat=.005;ft.lean*=.38
        for k in ft:
            if k!=ft.support:
                ax=narrow_anchor(n,x,g,h,k)[1]
                ft[k]=(ft[k][0],ax+(ft[k][1]-ax)*.7)
    return p
