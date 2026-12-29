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
  if e=='side':
   # Native, clean-shaven profile: reconstruct the round contour only where
   # the source moustache protrudes. The source rim is a stable quadratic
   # between unaffected rows, so no rectangle cut or smeared face is visible.
   img=P._phase2_get_material(n,'head-side',flip).convert('RGBA')
   q=np.array(img);R,G,B=[q[:,:,j].astype(float) for j in range(3)]
   edge=[];ys=list(range(305,334))+list(range(366,396))
   for y in ys:edge.append(np.flatnonzero(q[y,:,3]>128).max())
   poly=np.polyfit(ys,edge,2)
   for y in range(334,367):
    edge_x=int(round(np.polyval(poly,y)))
    rim=int(np.median([q[yy, int(round(np.polyval(poly,yy)))-5,0] for yy in (330,370)]))
    # retain material grading and face model; sample same horizontal skin
    # a few pixels left of the moustache at this native resolution.
    skin=np.mean(q[y,365:375,:3],axis=0)
    shade=np.mean(q[330,424:431,:3],axis=0)
    for x in range(378,454):
     if x>edge_x:q[y,x,3]=0
     elif x>=edge_x-12:
      q[y,x,:3]=shade;q[y,x,3]=255
     else:
      q[y,x,:3]=skin;q[y,x,3]=255
   # A small readable cartoon profile eye on the original window-facing
   # forehead/cheek plane. This is not a new character design.
   native=Image.fromarray(q);d=ImageDraw.Draw(native)
   d.ellipse((377,290,413,320),fill=(248,239,212,255),outline=(68,42,26,255),width=3)
   d.ellipse((400,299,411,313),fill=(52,34,24,255))
   q=np.array(native);R,G,B=[q[:,:,j].astype(float) for j in range(3)]
   cap=(B>R*1.09)&(B>G*1.02)&(q[:,:,3]>20);lum=.27*R+.58*G+.15*B
   for j,col in enumerate((113,48,57)):q[:,:,j]=np.where(cap,np.clip(lum/75*col,0,255),q[:,:,j]).astype('uint8')
   return P._warp(Image.fromarray(q),P.R.PARTS[n,'head-side']['pivot_px'],sc,ang,flip)
  tile,off=oldhead(n,e,gx,gy,b,m,sc,ang,flip)
  a=np.array(tile);r,g,bl=[a[:,:,j].astype(float) for j in range(3)]
  # Wine cap, short peak with source-native edge cleanup. Retain original ink.
  mask=(bl>r*1.09)&(bl>g*1.02)&(a[:,:,3]>20);lum=.27*r+.58*g+.15*bl
  for j,col in enumerate((113,48,57)):a[:,:,j]=np.where(mask,np.clip(lum/75*col,0,255),a[:,:,j]).astype('uint8')
  def native_mask(shape):
   src=P.R.part_img(n,'head-'+e).convert('RGBA');z=Image.new('RGBA',src.size);d=ImageDraw.Draw(z);d.rectangle((0,0,*src.size),fill=(0,0,0,0))
   # Keep full bounds registered with low-alpha white corner pixels.
   d.rectangle((0,0,src.width-1,src.height-1),outline=(0,0,0,1))
   shape(d)
   w,pos=P._warp(z,P.R.PARTS[n,'head-'+e]['pivot_px'],sc,ang,flip)
   c=Image.new('RGBA',tile.size);c.alpha_composite(w,(round(pos[0]-off[0]),round(pos[1]-off[1])));return np.array(c.getchannel('A'))
  # The canonical moustache is a distinctive identity marker; remove just
  # that ink island from this extra by sampling the same shaded facial skin.
  m0=native_mask(lambda d:d.ellipse((376,331,440,368) if e=='side' else (249,363,360,402),fill=(255,255,255,255)))>128
  dark=(r<185)&(g<137)&(bl<110); hole=nd.binary_dilation(m0&dark,iterations=max(1,round(sc*2)))
  if e=='side':
   # Inner face only; preserve original outer ink. Donor pixels are actual
   # shaded skin rather than neighbouring mouth or silhouette edge.
   hole &= nd.distance_transform_edt(a[:,:,3]>128)>max(2,sc*4)
  if np.any(hole):
   valid=(~hole)&(r>175)&(g>105)&(r>g*1.04)&(g>bl*1.17)&(a[:,:,3]>180) if e=='side' else ~hole
   inds=nd.distance_transform_edt(~valid,return_distances=False,return_indices=True); b0=a[inds[0],inds[1],:3].astype(float)
   soft=nd.gaussian_filter(b0,(1.6,1.6,0));a[hole,:3]=soft[hole].astype('uint8')
  # Shorten projecting visor only (not forehead or head ellipse).
  cut=native_mask(lambda d:d.polygon([(400,64),(493,64),(493,146),(408,146),(389,113)],fill=(255,255,255,255)))
  if e=='side':
   outside=native_mask(lambda d:d.rectangle((435,332,455,367),fill=(255,255,255,255)))
   a[:,:,3]=(a[:,:,3].astype(float)*(1-outside.astype(float)/255)).astype('uint8')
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
