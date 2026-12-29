"""Distinct non-recurring passenger adapted from authorized original cartoon parts.
Only foreground passenger rendering sets ACTIVE; no canonical Hassan asset changes."""
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
from scipy import ndimage as nd
from functools import lru_cache
ACTIVE=False
def install(P):
 oldhead=P._xhead;oldpart=P._xpart
 base=P.R.part_img('hassan','head-neutral').convert('RGBA')
 @lru_cache(120)
 def head(n,e,gx,gy,b,m,sc,ang,flip):
  tile,off=oldhead(n,e,gx,gy,b,m,sc,ang,flip)
  a=np.array(tile);r,g,bl=[a[:,:,j].astype(float) for j in range(3)]
  # Wine cap, short peak with source-native edge cleanup. Retain original ink.
  mask=(bl>r*1.09)&(bl>g*1.02)&(a[:,:,3]>20);lum=.27*r+.58*g+.15*bl
  for j,col in enumerate((113,48,57)):a[:,:,j]=np.where(mask,np.clip(lum/75*col,0,255),a[:,:,j]).astype('uint8')
  def native_mask(shape):
   z=Image.new('RGBA',base.size);z.putalpha(base.getchannel('A'));d=ImageDraw.Draw(z);d.rectangle((0,0,*base.size),fill=(0,0,0,0))
   # Keep full bounds registered with low-alpha white corner pixels.
   d.rectangle((0,0,base.width-1,base.height-1),outline=(0,0,0,1))
   shape(d)
   w,pos=P._warp(z,P.R.PARTS[n,'head-'+e]['pivot_px'],sc,ang,flip)
   c=Image.new('RGBA',tile.size);c.alpha_composite(w,(round(pos[0]-off[0]),round(pos[1]-off[1])));return np.array(c.getchannel('A'))
  # The canonical moustache is a distinctive identity marker; remove just
  # that ink island from this extra by sampling the same shaded facial skin.
  m0=native_mask(lambda d:d.ellipse((249,363,360,402),fill=(255,255,255,255)))>128
  dark=(r<185)&(g<137)&(bl<110); hole=nd.binary_dilation(m0&dark,iterations=max(1,round(sc*2)))
  if np.any(hole):
   inds=nd.distance_transform_edt(hole,return_distances=False,return_indices=True); b0=a[inds[0],inds[1],:3].astype(float)
   soft=nd.gaussian_filter(b0,(1.6,1.6,0));a[hole,:3]=soft[hole].astype('uint8')
  # Shorten projecting visor only (not forehead or head ellipse).
  cut=native_mask(lambda d:d.polygon([(400,64),(493,64),(493,146),(408,146),(389,113)],fill=(255,255,255,255)))
  # Keep the complete rounded original brim; color and clean-shaven face
  # distinguish the extra without introducing an abruptly clipped contour.
  return Image.fromarray(a),off
 @lru_cache(120)
 def part(n,k,sc,ang,flip):
  tile,off=oldpart(n,k,sc,ang,flip)
  if k!='torso':return tile,off
  a=np.array(tile);r,g,b=[a[:,:,j].astype(float) for j in range(3)];mask=(r>g*1.10)&(g>b*1.07)&(r>75)&(a[:,:,3]>20);lum=.27*r+.58*g+.15*b
  for j,col in enumerate((52,127,123)):a[:,:,j]=np.where(mask,np.clip(lum/135*col,0,255),a[:,:,j]).astype('uint8')
  return Image.fromarray(a),off
 P._xhead=lambda n,*args:head(n,*args) if n=='hassan' and ACTIVE else oldhead(n,*args)
 P._xpart=lambda n,*args:part(n,*args) if n=='hassan' and ACTIVE else oldpart(n,*args)
