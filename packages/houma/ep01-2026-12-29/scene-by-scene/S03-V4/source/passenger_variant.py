"""Distinct non-recurring passenger adapted from authorized original cartoon parts.
Only foreground passenger rendering sets ACTIVE; no canonical Hassan asset changes."""
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
from scipy import ndimage as nd
from functools import lru_cache
ACTIVE=False
TURN=0.0
LOOK=0.0
def install(P):
 oldhead=P._xhead;oldpart=P._xpart
 base=P.R.part_img('hassan','head-neutral').convert('RGBA')
 @lru_cache(2)
 def clean_turn_base(flip):
  # Use the same material-rendered approved head silhouette/hat, erase
  # only the old facial ink and sclera so one coherent face can rotate.
  img=P._phase2_get_material('hassan','head-tracking',flip).convert('RGBA')
  a=np.array(img);r,g,b=[a[:,:,i].astype(float) for i in range(3)]
  # Blank native head-base is available in the original approved cast
  # kit; reuse its exact material-lit skin inside only the face. Keep the
  # clean neutral outline and cap, because their alpha boundary is superior.
  blank=np.array(P._phase2_get_material('hassan','head-base',flip).convert('RGBA'))
  mm=Image.new('L',img.size);md=ImageDraw.Draw(mm);md.rounded_rectangle((143,180,430,453),radius=24,fill=255)
  weight=np.asarray(mm.filter(ImageFilter.GaussianBlur(3))).astype(float)/255
  for i in range(3):a[:,:,i]=np.uint8(np.clip(a[:,:,i]*(1-weight)+blank[:,:,i]*weight,0,255))
  # Ghost eyebrow fragments on the base are shallow; softly sample clean
  # nearby material skin rather than flattening the entire face.
  yy,xx=np.indices(r.shape)
  ghost=(((xx-206)/32)**2+((yy-218)/16)**2<1)|(((xx-359)/32)**2+((yy-218)/16)**2<1)
  near=nd.gaussian_filter(ghost.astype(float),4)
  _,inds=nd.distance_transform_edt(ghost,return_indices=True)
  for i in range(3):
   donor=nd.gaussian_filter(a[inds[0],inds[1],i].astype(float),3.0)
   a[:,:,i]=np.uint8(np.clip(a[:,:,i]*(1-near)+donor*near,0,255))
  # Same burgundy color and original cap rim already accepted by owner.
  rr,gg,bb=[a[:,:,j].astype(float) for j in range(3)]
  cap=(bb>rr*1.09)&(bb>gg*1.02)&(a[:,:,3]>20);lum=.27*rr+.58*gg+.15*bb
  for j,col in enumerate((113,48,57)):a[:,:,j]=np.where(cap,np.clip(lum/75*col,0,255),a[:,:,j]).astype('uint8')
  return Image.fromarray(a)
 @lru_cache(180)
 def turn_head(n,e,gx,gy,b,m,sc,ang,flip,turn_i,look_i):
  u=turn_i/48.0; look=look_i/32.0
  # One registered face, no crossfade between dissimilar head plates.
  # Eyes lead; far eye naturally foreshortens and disappears only at edge;
  # remaining eye and mouth travel continuously across the round head.
  img=clean_turn_base(flip).copy();d=ImageDraw.Draw(img)
  ink=(64,38,25,255);white=(252,245,221,255)
  near_x=194+203*u;far_x=298+174*u
  near_y=328-7*u;far_y=326-5*u
  close=max(0,min(1,b/8))
  def eye(x,y,w,h,far=False):
   if w<3:return
   hh=max(1.8,h*(1-.93*close));ww=w
   # Position pupil toward the window ahead of the neck turn.
   if close>.91:
    d.arc((x-ww/2,y-2,x+ww/2,y+5),3,177,fill=ink,width=max(2,round(w*.045)))
    return
   d.ellipse((x-ww/2,y-hh/2,x+ww/2,y+hh/2),fill=white,outline=ink,width=max(1,round(w*.033)))
   rad=max(2.2,min(w*.145,hh*.30));px=x+min(w*.30,w*(.06+.21*look));py=y+hh*.018
   d.ellipse((px-rad,py-rad*1.20,px+rad,py+rad*1.20),fill=ink)
   d.ellipse((px-rad*.38,py-rad*.55,px-rad*.07,py-rad*.20),fill=(247,231,188,255))
  # At profile the far eye is hidden, not duplicated or transparent.
  near_w=76-38*u;near_h=57-27*u
  far_factor=max(0,1-(u/.78)**2)
  far_w=73*far_factor;far_h=54*max(.25,far_factor)
  # Narrow far eye before the curved silhouette occludes it.
  far_w=min(far_w,max(0,2*(461-far_x)))
  eye(near_x,near_y,near_w,near_h)
  eye(far_x,far_y,far_w,far_h,True)
  def brow(cx,cy,w,fade):
   if w<5 or fade<.04:return
   hh=8*fade;d.arc((cx-w/2,cy-hh,cx+w/2,cy+hh),194,346,fill=ink,width=max(1,round(6*fade)))
  brow(near_x,near_y-56+20*u,62-26*u,1-.55*u)
  brow(far_x,far_y-52+14*u,far_w*.92,far_factor)
  mx=247+174*u;my=416-12*u;mw=36-12*u
  d.arc((mx-mw/2,my-4,mx+mw/2,my+5),195,345,fill=ink,width=4)
  # Continuous mild foreshortening about unchanged neck pivot, matching
  # approved profile scale without shifting torso or hat off the skull.
  sy=1-.14*u;sx=1-.035*u
  im=img.resize((round(img.width*sx),round(img.height*sy)),Image.Resampling.LANCZOS)
  pivot=(247*sx,536*sy)
  return P._warp(im,pivot,sc,ang,flip)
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
 P._xhead=lambda n,*args:turn_head(n,*args,round(TURN*48),round(LOOK*32)) if n=='hassan' and ACTIVE else oldhead(n,*args)
 P._xpart=lambda n,*args:part(n,*args) if n=='hassan' and ACTIVE else oldpart(n,*args)
