# Imported 2026-12-25 from Free Delivery canonical snapshot (619-entry final-source.zip,
# sha256 459beed5...), path/config adaptations only; see docs/FREE-DELIVERY-INTEGRATION.md.
"""Houma Free Delivery • original parametric Moroccan furniture and lettering.
PIL coordinate convention: base_xy is the FRONT feet-line center; width = front
nominal width irrespective of yaw. Positive angle is clockwise on screen, while
positive yaw brings the right hand closer. All physical sockets use this same
orthographic camera. The optional portable pre-bake requires only Pillow.
© Houma project. No paid tools, no externally downloaded art.
"""
from functools import lru_cache
from pathlib import Path
import math, ctypes, subprocess, os, tempfile, hashlib, json, stat
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from p3_props_geometry import objects,E,F
HERE=Path(__file__).resolve().parent
import sys as _sys; _sys.path.insert(0,str(HERE))
import config as _config
ART=_config.art_dir()/'p3_props'
ALIASES={'trolley':'dolly','cart':'dolly','paper':'receipt','slip':'receipt','order':'receipt','pillow':'cushion','couch':'sofa'}
KEYS={
'sofa':{'base':(0,0,0),'grip_left':(-.446,-.060,.095),'grip_right':(.446,-.060,.095),'seat':(0,.112,.2345),'foot_left':(-.437,-.007,.001),'foot_right':(.437,-.007,.001),'foot_back_left':(-.437,.312,.001),'foot_back_right':(.437,.312,.001),'back_top':(0,.307,.414),'cushion_left':(-.200,.112,.207),'cushion_right':(.200,.112,.207),'loose_cushion':(-.268,.110,.2754),'cushion_grip':(-.268,.110,.3305)},
'dolly':{'base':(0,0,0),'deck':(0,0,.158),'deck_center':(0,.132,.158),'grip_left':(-.490,.132,.110),'grip_right':(.490,.132,.110),'wheel_left':(-.373,.007,0),'wheel_right':(.373,.007,0),'wheel_back_left':(-.373,.259,0),'wheel_back_right':(.373,.259,0)},
'cushion':{'base':(0,0,0),'center':(0,0,.343),'grip_left':(-.41,-.032,.38),'grip_right':(.41,-.032,.32),'grip_top':(0,0,.658),'grip':(0,0,.658),'cushion_grip':(0,0,.658)}
}
for d in KEYS.values():d['handle_left']=d['grip_left'];d['handle_right']=d['grip_right']
def kind3(kind):return ALIASES.get(str(kind).lower(),str(kind).lower())
def project3(point,yaw=0):
 x,d,z=point;t=math.radians(float(yaw));c=math.cos(t);s=math.sin(t)
 return (x*c+d*s,-F*z-E*(-x*s+d*c))
def _rolled(point,base,width,angle):
 x,y=point;r=math.radians(angle);c=math.cos(r);s=math.sin(r)
 return (float(base[0]+width*(c*x-s*y)),float(base[1]+width*(s*x+c*y)))
def _receipt_layout(folded):
 h=.558 if folded else 1.004
 keys={'base':(0,0),'center':(0,-h*.5),'grip_left':(-.47,-h*.44),'grip_right':(.47,-h*.44),'order':(.257,-h+.284),'grip':(0,-h*.5),'order_number':(.257,-h+.284)}
 if not folded:keys['door']=keys['door_number']=(.255,-.204)
 return h,keys
def anchors3(kind,base_xy,width,angle=0,yaw=0,cushion_visible=True,folded=True,*,tilt=None,legs=True,**opts):
 kind=kind3(kind);angle=float(angle if tilt is None else tilt)
 if kind=='receipt':
  h,k=_receipt_layout(folded); squish=.20+.80*abs(math.cos(math.radians(yaw)))
  return {n:_rolled((x*squish,y),base_xy,width,angle) for n,(x,y) in k.items()}
 return {n:_rolled(project3(p,yaw),base_xy,width,angle) for n,p in KEYS[kind].items() if cushion_visible or n not in ('loose_cushion','cushion_grip') or kind=='cushion'}
def _normal(v):return v/np.maximum(1e-12,np.linalg.norm(v,axis=-1,keepdims=True))
@lru_cache(maxsize=12)
def arrays(kind,visible,legs):
 verts=[];nr=[];uvs=[];mats=[];cols=[];faces=[];i=0
 for n,v,no,uv,face,col,mat in objects(kind,visible,legs):
  verts.append(v);nr.append(no);uvs.append(uv);mats.append(np.full(len(v),mat));cols.append(np.tile(col,(len(v),1)));faces.append(face+i);i+=len(v)
 return np.concatenate(verts),np.concatenate(nr),np.concatenate(uvs),np.concatenate(cols),np.concatenate(mats),np.vstack(faces).astype('int32')
@lru_cache(maxsize=1)
def raster():
 src=HERE/'p3_props_raster.c'
 key=hashlib.sha256(src.read_bytes()).hexdigest()[:12]
 # Never load a shared object from a world-writable directory by filename.
 # Use a user-private verified subdirectory and atomic unique compiler outputs.
 try:
  ident=os.getuid(); home=Path(os.environ.get('TMPDIR') or '/tmp')/('houma-raster-'+str(ident))
  home.mkdir(mode=0o700,exist_ok=True); hs=home.lstat()
  if hs.st_uid!=ident or not stat.S_ISDIR(hs.st_mode) or hs.st_mode&0o077:return None
  lib=home/('raster-'+key+'.so')
  try:ls=lib.lstat()
  except FileNotFoundError:
   fd,tmpname=tempfile.mkstemp(prefix='.compile-',suffix='.so',dir=home);os.close(fd);tmp=Path(tmpname)
   try:
    subprocess.run(['cc','-std=c99','-O3','-fPIC','-shared',str(src),'-o',str(tmp),'-lm'],check=True,capture_output=True)
    os.chmod(tmp,0o500);os.replace(tmp,lib)
   finally:tmp.unlink(missing_ok=True)
   ls=lib.lstat()
  if ls.st_uid!=ident or not stat.S_ISREG(ls.st_mode) or ls.st_mode&0o022:return None
  fn=ctypes.CDLL(str(lib)).paint3
 except (AttributeError,OSError,subprocess.CalledProcessError):return None
 fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int]
 return fn
def _name(kind,visible,legs,yaw):return f'{kind}-{int(visible) if kind=="sofa" else 1}-{int(legs) if kind=="sofa" else 1}-{int(yaw):+04}'
@lru_cache(maxsize=1)
def atlas_manifest():
 path=ART/'atlas.json';return json.loads(path.read_text()) if path.exists() else {}
@lru_cache(maxsize=36)
def _render_mesh(kind,yaw,visible,legs,level):
 v,n,uv,base,mat,f=arrays(kind,visible,legs)
 a=math.radians(yaw);c,s=math.cos(a),math.sin(a)
 xx=v[:,0]*c+v[:,1]*s;dd=-v[:,0]*s+v[:,1]*c;yy=-v[:,2]*F-dd*E; depth=-dd*F+v[:,2]*E
 # Camera-space soft sun and ambient colour. Fresnel velvet gently lifts the
 # rolled edges; metal alone gets sharp highlights. Both cast direction and
 # grain belong to the object, so a yaw turn does not turn the fabric inside out.
 nx=n[:,0]*c+n[:,1]*s;nd=-n[:,0]*s+n[:,1]*c;nz=n[:,2]
 normal=np.column_stack([nx,nd,nz]);light=_normal(np.array([-.36,-.49,.79]));view=np.array([0.,-F,E]);half=_normal(view+light)
 direct=np.maximum(normal@light,0);Fres=(1-np.clip(normal@view,0,1))**3
 shade=.58+.43*direct+.10*np.maximum(nz,0)-.09*np.maximum(-nz,0)
 shade-=.032*np.exp(-np.maximum(v[:,2],0)*5)
 spec=np.where(mat==4,np.maximum(0,normal@half)**19*.35,np.maximum(0,normal@half)**9*.073)
 cloth=(mat==1)
 # Contact shadow wash on the back cushions at seatline, never global silhouette AO.
 backed=(v[:,1]>.177)&(v[:,2]>.215)&(v[:,2]<.29)&cloth
 shade[backed]-=.065*np.clip((.29-v[backed,2])/.075,0,1)
 shade+=cloth*.060*Fres
 rgb=base*shade[:,None]+spec[:,None]*[95,84,53]+cloth[:,None]*Fres[:,None]*[8,12,11]
 L=int(math.floor(xx.min()*level))-3;T=int(math.floor(yy.min()*level))-3;R=int(math.ceil(xx.max()*level))+3;B=int(math.ceil(yy.max()*level))+3
 xx=xx*level-L;yy=yy*level-T;data=np.column_stack([xx,yy,depth,rgb,uv,mat]).astype('float32');im=np.zeros((B-T,R-L,4),'uint8')
 native=raster()
 if native is None:
  M=atlas_manifest();near=15*round(float(yaw)/15);key=_name(kind,visible,legs,near)
  if key not in M:raise RuntimeError('No C compiler or matching baked Houma prop atlas. Bake with python source/p3_props.py --bake on a developer machine.')
  info=M[key];return Image.open(ART/(key+'.png')).convert('RGBA'),tuple(info['origin']),int(info['level'])
 zbuf=np.full((B-T,R-L),-1e10,'float32');native(im.ctypes.data,zbuf.ctypes.data,R-L,B-T,data.ctypes.data,f.ctypes.data,len(f))
 return Image.fromarray(im),(-L,-T),level
@lru_cache(maxsize=4)
def _font(size,heavy=False):
 for pref in ['DejaVuSans-Bold.ttf' if heavy else 'DejaVuSans.ttf','Arial.ttf']:
  try:return ImageFont.truetype(pref,size)
  except OSError:pass
 return ImageFont.load_default(size=size)
@lru_cache(maxsize=2)
def _receipt(folded):
 w=900;h,keys=_receipt_layout(folded);hh=round(w*h); p=15
 im=Image.new('RGBA',(w+2*p,hh+2*p),(0,0,0,0));d=ImageDraw.Draw(im);x=p;y=p
 d.rounded_rectangle((x+1,y+1,x+w-1,y+hh-1),radius=15,fill=(239,217,165),outline=(119,93,63),width=4); d.rounded_rectangle((x+12,y+11,x+w-12,y+hh-13),radius=6,outline=(184,151,102),width=2)
 d.rectangle((x+27,y+24,x+w-27,y+hh-29),fill=(245,228,186),outline=(178,151,109),width=2)
 def text(xx,yy,t,sz,ink=(35,67,66),bold=False):d.text((x+xx,y+yy),t,font=_font(sz,bold),fill=ink,stroke_width=0)
 d.rectangle((x+48,y+46,x+239,y+89),fill=(41,74,72));text(58,52,'MARRAKECH',26,(242,225,180),True);text(256,52,'MOBILIER DU QUARTIER',26,bold=True)
 text(48,106,'BON DE LIVRAISON',54,bold=True)
 text(641,114,'ديال التوصيل',28)
 d.line((x+48,y+182,x+w-48,y+182),fill=(54,81,78),width=4)
 def number(label,small,num,top):
  text(52,top+37,label,32,bold=True);text(53,top+94,small,20,(85,94,84))
  d.rounded_rectangle((x+523,y+top+13,x+839,y+top+163),radius=10,outline=(154,61,38),width=5);text(581,top-3,num,113,(147,61,42),True)
 number('COMMANDE','RÉF. DU MAGASIN','21',193)
 d.line((x+48,y+385,x+w-48,y+385),fill=(168,156,127),width=2);text(49,404,'PIÈCE : 1 CANAPÉ  ·  LIVRAISON À DOMICILE',23,bold=True)
 if not folded:
  f=round(w*.545)
  for i,col in enumerate([(181,153,112),(209,183,136),(221,198,150),(237,216,174)]):d.rectangle((x+26,y+f+i*3,x+w-27,y+f+(i+1)*3),fill=col)
  d.rectangle((x+49,y+f+43,x+233,y+f+81),fill=(141,73,47));text(56,f+47,'DESTINATION',23,(244,228,187),True);number('PORTE','N° DE LA MAISON','12',f+91)
  text(49,hh-88,'VÉRIFIER LE NUMÉRO AVANT DE DÉPOSER.',22,bold=True);text(570,hh-91,'شوف رقم الباب',24)
 return im,(w/2+p,hh+p),w
@lru_cache(maxsize=48)
def _scaled(kind,yaw,vis,leg,fold,width):
 if kind=='receipt':
  src,org,level=_receipt(fold);sq=.20+.80*abs(math.cos(math.radians(yaw)));sx=width*sq/level;sy=width/level
 else:
  level=960 if width>=510 else 600;src,org,level=_render_mesh(kind,yaw,vis,leg,level);sx=sy=width/level
 size=(max(1,round(src.width*sx)),max(1,round(src.height*sy)));im=src.resize(size,Image.Resampling.LANCZOS) if src.size!=size else src
 return im,(org[0]*sx,org[1]*sy)
def draw3(frame,kind,base_xy,width,angle=0,yaw=0,cushion_visible=True,folded=True,*,tilt=None,legs=True,opacity=1,**opts):
 kind=kind3(kind); width=float(width);angle=float(angle if tilt is None else tilt);yaw=float(yaw)
 anc=anchors3(kind,base_xy,width,angle,yaw,cushion_visible,folded,legs=legs)
 if width<=0 or opacity<=0:return anc
 # Fine quantization (<0.09 degree sprite angle error) bounds temporal jitter.
 # Stable anatomical contact uses the requested continuous angle, not quantization.
 src,(ox,oy)=_scaled(kind,round(yaw*6)/6,bool(cushion_visible),bool(legs),bool(folded),max(1,round(width)))
 if abs(angle)>.03:
  a=math.radians(angle);c,s=math.cos(a),math.sin(a); corners=[(0,0),(src.width,0),(0,src.height),(src.width,src.height)]
  P=[((x-ox)*c-(y-oy)*s,(x-ox)*s+(y-oy)*c) for x,y in corners]
  L=math.floor(min(p[0] for p in P))-1;T=math.floor(min(p[1] for p in P))-1;R=math.ceil(max(p[0] for p in P))+1;B=math.ceil(max(p[1] for p in P))+1
  src=src.transform((R-L,B-T),Image.Transform.AFFINE,(c,s,ox+c*L+s*T,-s,c,oy-s*L+c*T),Image.Resampling.BICUBIC)
  ox=-L;oy=-T
 if opacity<.999:src=src.copy();src.putalpha(src.getchannel('A').point(lambda a:round(a*opacity)))
 loc=(round(base_xy[0]-ox),round(base_xy[1]-oy))
 if frame.mode=='RGBA':frame.alpha_composite(src,loc)
 else:frame.paste(src,loc,src)
 return anc
def bake():
 ART.mkdir(exist_ok=True,parents=True);out={}
 for kind in ['sofa','dolly','cushion']:
  for vis in ([True,False] if kind=='sofa' else [True]):
   for k in range(-90,91,15):
    im,org,level=_render_mesh(kind,k,vis,True,960);key=_name(kind,vis,True,k);im.save(ART/(key+'.png'),compress_level=5);out[key]={'origin':org,'level':level}
 for fold in [True,False]:
  im,org,level=_receipt(fold);im.save(ART/('receipt-'+('folded' if fold else 'open')+'.png'))
 (ART/'atlas.json').write_text(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--bake',action='store_true');args=p.parse_args()
 if args.bake:bake()
