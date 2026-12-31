# Imported 2026-12-25 from Free Delivery canonical snapshot (619-entry final-source.zip,
# sha256 459beed5...), path/config adaptations only; see docs/FREE-DELIVERY-INTEGRATION.md.
"""Environment-only finishing pass: edge-guided pigment breakup on the
path-traced base. Crops, camera geometry and lighting are never replaced.
Usage: python exterior_finish.py RAW_IMAGE.jpg OUT_IMAGE.jpg [--scene street]
The geometry/lighting script can be rendered offline to /tmp/houma_exterior_raw.
"""
from PIL import Image, ImageFilter
import numpy as np, argparse
from scipy.ndimage import gaussian_filter, uniform_filter, median_filter
from pathlib import Path

def guide(rgb, I, r, eps):
    J=I[:,:,None];mean_I=uniform_filter(I,r,mode='reflect');mean_p=uniform_filter(rgb,(r,r,1),mode='reflect')
    cov=uniform_filter(J*rgb,(r,r,1),mode='reflect')-mean_I[:,:,None]*mean_p
    var=uniform_filter(I*I,r,mode='reflect')-mean_I**2
    a=cov/(np.maximum(var,0)[:,:,None]+eps)
    b=mean_p-a*mean_I[:,:,None]
    return uniform_filter(a,(r,r,1))*J+uniform_filter(b,(r,r,1))
def finish(src,dst,scene):
    raw=np.asarray(Image.open(src).convert('RGB'),dtype=np.float32)/255.;h,w=raw.shape[:2]
    lum=np.sum(raw*np.array([.23,.64,.13],np.float32),axis=2)
    # Fireflies are transient Monte Carlo noise, not weather or texture. Feed
    # a robust luma guide to multiple scale edge-preserving filters.
    guide_l=median_filter(lum,size=3,mode='reflect')
    I=gaussian_filter(guide_l,.63)
    rgb=guide(raw,I,7,.026**2)
    rgb=.48*rgb+.52*guide(rgb,gaussian_filter(I,.7),11,.026**2)
    # Pigment: colours slightly cohere around actual material boundaries,
    # rendering plaster, damp rooftops and light reflections distinct.
    y,x=np.ogrid[:h,:w];x=(x+.5)/w;y=(y+.5)/h
    l=np.sum(rgb*np.array([.23,.64,.13],np.float32),axis=2)
    # White point and blue-hour grading follow the warmed window region.
    shade=np.clip((.52-l)/.46,0,1)**1.3; sun=np.clip((l-.46)/.50,0,1)
    rgb*=np.array([.96,1.00,1.018],dtype=np.float32)
    rgb+=np.stack((-.027*shade+.023*sun,-.003*shade+.005*sun,.031*shade-.032*sun),axis=2)
    chrom=(rgb-l[:,:,None]);rgb=l[:,:,None]+chrom*1.12
    focus=(.54,.53) if scene=='street' else (.58,.60)
    dist=((x-focus[0])/(.72 if w>h else .85))**2+((y-focus[1])/.84)**2
    edge=np.clip((dist-.30),0,1)
    rgb*=1-.18*edge[:,:,None]
    # Gentle photographic halation local to practicals, avoiding fake light
    # discs. Painting tooth is fixed in set coordinates, not temporal noise.
    br=np.clip((l-.80)*1.4,0,.26);halo=gaussian_filter(br,max(2,min(h,w)*.008));rgb+=halo[:,:,None]*np.array([.09,.053,.016],np.float32)
    rng=np.random.default_rng(813 if scene=='street' else 365);stain=np.asarray(Image.fromarray(rng.integers(20,235,(max(10,h//24),max(10,w//42)),dtype=np.uint8)).resize((w,h),Image.Resampling.BICUBIC),np.float32)/255.-.5
    fine=np.asarray(Image.fromarray(rng.integers(24,230,(max(10,h//3),max(10,w//9)),dtype=np.uint8)).resize((w,h),Image.Resampling.BICUBIC),np.float32)/255.-.5
    rgb+=(.009*stain+.0037*fine)[:,:,None]
    # Tint inked boundaries slightly umber, retaining specular details and
    # thin copper wiring; no broad Photoshop-style outlines.
    g0=gaussian_filter(I,1);g1=gaussian_filter(I,3)
    ink=np.clip(g1-g0-.025,0,.12);rgb-=ink[:,:,None]*np.array([.12,.17,.20],np.float32)
    p=Path(dst);p.parent.mkdir(parents=True,exist_ok=True);Image.fromarray(np.uint8(np.clip(rgb*255+.5,0,255))).save(p,quality=94,subsampling=0,optimize=True)
if __name__=='__main__':
 q=argparse.ArgumentParser();q.add_argument('src');q.add_argument('dst');q.add_argument('--scene',choices=['street','terrace'],required=True);args=q.parse_args();finish(args.src,args.dst,args.scene)
