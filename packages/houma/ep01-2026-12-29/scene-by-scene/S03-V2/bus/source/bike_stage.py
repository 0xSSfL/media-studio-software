"""Existing adult red cycle, actual roller angle and wall-side stop."""
from PIL import Image,ImageDraw,ImageFilter
import numpy as np,math,functools
from pathlib import Path
from stage_hd import factor,rect,xy
ROOT=Path(__file__).resolve().parent.parent
W,H=1280,720
STEEL=Image.open(ROOT/'bike-steel.png').convert('RGBA')
theta=math.radians(15.5);ca,si=math.cos(theta),math.sin(theta);sx=.38;sy=.53
A=np.array([[-sx*ca,sy*si],[sx*si,sy*ca]])
front=np.array([540.,546.]);target=np.array([881.,499.]);off=target-A @ front
def transform(p):return tuple(A @ np.array(p)+off)
FRONT=transform((540,546));REAR=transform((160,546));GRIP=transform((406,207))
# Angled historical cycle points; stage contact uses same mapped world position.
def progress(f):
 u=max(0,min(1,(f-632)/64));return u*u*(3-2*u)
def bike_position(f):
 d=420*(1-progress(f));return d,-.30*d
def bike_grip(f):
 dx,dy=bike_position(f);return GRIP[0]+dx,GRIP[1]+dy
def wheel_contacts(f):
 dx,dy=bike_position(f);return [(x+dx,y+dy) for x,y in (FRONT,REAR)]
@functools.lru_cache(8)
def tile_at(angle):
 im=Image.new('RGBA',STEEL.size);d=ImageDraw.Draw(im)
 for x,y,rx,ry in [(160,430,98,102),(540,430,99,102)]:
  for k in range(28):
   z=k*2*math.pi/28+angle
   d.line((x,y,x+rx*math.cos(z),y+ry*math.sin(z)),fill=(143,124,103,220) if k%3==0 else (90,79,71,190),width=1)
 im.alpha_composite(STEEL);d=ImageDraw.Draw(im)
 d.line((312,454,269,493),fill=(71,62,55,255),width=10);d.line((312,452,269,491),fill=(180,164,138,255),width=5);d.rounded_rectangle((250,489,286,497),radius=2,fill=(52,45,41,255))
 return im
@functools.lru_cache(4)
def transformed_final(scale):
 return transform_tile(tile_at(round(420/(113*sx),6)),0.,0.,scale)
def transform_tile(im,dx,dy,scale):
 # Direct high-density raster from historical source, not enlarging the old
 # baked bike. Return tight tile and stage origin for efficient compositing.
 mat=A*scale;ofs=(off+np.array([dx,dy]))*scale
 corners=np.array([mat @ np.array([x,y])+ofs for x,y in [(0,0),(700,0),(700,550),(0,550)]])
 lo=np.floor(corners.min(0)).astype(int)-2;hi=np.ceil(corners.max(0)).astype(int)+2
 inv=np.linalg.inv(mat);tran=inv @ (lo-ofs)
 return im.transform(tuple(hi-lo),Image.Transform.AFFINE,tuple(np.column_stack((inv,tran)).ravel()),Image.Resampling.BICUBIC),tuple(lo)
def draw_bike(frame,f):
 if f<632:return None
 scale=factor(frame);dx,dy=bike_position(f);angle=(420-dx)/(113*sx)
 p=wheel_contacts(f);d=ImageDraw.Draw(frame)
 for x,y in p:
  d.ellipse(rect((x-15,y-2,x+15,y+5),scale),fill=(58,40,48,135))
 if f>=696:tile,xy0=transformed_final(scale)
 else:tile,xy0=transform_tile(tile_at(round(angle,6)),dx,dy,scale)
 frame.alpha_composite(tile,xy0)
 return {'front':p[0],'rear':p[1],'grip':bike_grip(f),'wheel_angle_rad':angle,'travel':420-dx,'held':True}
