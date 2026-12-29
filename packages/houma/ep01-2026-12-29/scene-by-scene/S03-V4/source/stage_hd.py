"""S02 source-space supersampling. Logical coordinates/cues stay untouched."""
from PIL import Image,ImageDraw
import copy, functools
W,H=1280,720
SS=2
FILT=Image.Resampling.LANCZOS
def factor(frame):return frame.width//W
def xy(v,s):return tuple(float(x)*s for x in v)
def rect(v,s):return tuple(round(x*s) for x in v)
def stage(cin):
 if not hasattr(cin,'_hd_plate'):cin._hd_plate=cin.start().resize((W*SS,H*SS),FILT)
 return cin._hd_plate.copy()
def mask_to(mask,frame):
 return mask if mask.size==frame.size else mask.resize(frame.size,FILT)
def scaled_pose(p,s):
 q=copy.deepcopy(p)
 for k in ('hands','grips','feet'):
  setattr(q,k,{name:xy(v,s) for name,v in getattr(p,k).items()})
 return q
def logical_receipt(r,s):
 if s==1:return r
 out={}
 for k,v in r.items():
  if isinstance(v,dict):out[k]={part:tuple(float(x)/s for x in pt) for part,pt in v.items()}
  elif k=='neck':out[k]=tuple(float(x)/s for x in v)
  else:out[k]=v
 return out
def draw_scaled(P,frame,n,x,g,h,p,flip=False):
 s=factor(frame);return logical_receipt(P.draw_actor(frame,n,x*s,g*s,h*s,scaled_pose(p,s),flip),s)
def line(draw,points,s,**kwargs):
 if 'width' in kwargs:kwargs['width']=max(1,round(kwargs['width']*s))
 if isinstance(points[0],(int,float)):points=rect(points,s)
 else:points=[xy(p,s) for p in points]
 draw.line(points,**kwargs)
