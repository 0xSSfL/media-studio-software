"""Local corrective cleanup of duplicated pale brow pigment on historical
Amin custom tracking face. Original part files are untouched."""
import numpy as np
from PIL import Image
from functools import lru_cache
def clean(im):
 a=np.array(im.convert('RGBA'));h,w=a.shape[:2]
 # Original tracking face is 508x545. Paint residual pale eyebrow only, never
 # actual dark brows or cap outline. Sample from surrounding same-skin region.
 y,x=np.ogrid[:h,:w];xx=x*508/w;yy=y*545/h
 for cx,cy,rx,ry,yt,yb in [(230,205,53,19,184,223),(388,180,51,19,158,198)]:
  # residual stroke has orange contrast and lower green than skin around it.
  m=np.clip((1-((xx-cx)/rx)**2-((yy-cy)/ry)**2)*3,0,1)
  m*=((a[:,:,0]>170)&(a[:,:,1]>110)&(a[:,:,3]>200))
  yt=int(yt*h/545);yb=int(yb*h/545);q=np.clip((y-yt)/(yb-yt),0,1)
  target=np.array([255.,187.,103.])[None,None,:]
  a[:,:,:3]=np.uint8(a[:,:,:3]*(1-m[:,:,None])+target*m[:,:,None])
 return Image.fromarray(a)
def mount_correction(P):
 original=P._head
 @lru_cache(maxsize=100)
 def altered(n,e,gx,gy,b,m):
  im=original(n,e,gx,gy,b,m)
  return clean(im) if n=='amin' and e in ('tracking','sheepish','wince','deadpan') else im
 P._head=altered
