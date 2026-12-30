# Imported 2026-12-25 from Free Delivery canonical snapshot (619-entry final-source.zip,
# sha256 459beed5...), path/config adaptations only; see docs/FREE-DELIVERY-INTEGRATION.md.
"""Authoring masters: named triangle meshes in couch-width units, x right, y back,
z up. All drawn shapes, upholstery deformation, fittings, and kilim are original.
Native mesh export is handled by p3_props_blender.py; no .blend needed to animate."""
from functools import lru_cache
import math
import numpy as np
F=float(np.cos(np.deg2rad(18))); E=float(np.sin(np.deg2rad(18)))
CLOTH=(31,107,104); LIGHT=(45,127,118); PIPING=(92,146,127); DARK=(20,62,66)
BRASS=(207,145,67); BRASSEDGE=(238,184,102); CEDAR=(117,66,39); MID=(155,91,43); METAL=(54,75,78)
def norm(a):
 return a/np.maximum(1e-14,np.sqrt((a*a).sum(axis=-1,keepdims=True)))
def _array(x):
 return np.asarray(x,float)
def _mesh(name,verts,normals,uv,faces,col,mat):
 return (name,_array(verts).reshape(-1,3),_array(normals).reshape(-1,3),_array(uv).reshape(-1,3),np.array(faces,np.int32).reshape(-1,3),_array(col),mat)
def box(name,center,size,col,power=7,mat=1,div=8,tuft=0,tilt=0,twist=0):
 ctr=_array(center);sz=_array(size)/2; L=[];V=[];N=[];T=[];U=[]
 rot=np.array([[math.cos(twist),0,math.sin(twist)],[0,1,0],[-math.sin(twist),0,math.cos(twist)]])
 tiltR=np.array([[1,0,0],[0,math.cos(tilt),-math.sin(tilt)],[0,math.sin(tilt),math.cos(tilt)]])
 rot=rot@tiltR
 for ax,sgn,axU,axV in [(0,1,1,2),(0,-1,1,2),(1,1,0,2),(1,-1,0,2),(2,1,0,1),(2,-1,0,1)]:
  D=max(div,22) if tuft and ax==1 and sgn==-1 else div
  s=np.linspace(-1,1,D+1);uu,vv=np.meshgrid(s,s,indexing='xy')
  def pos(u,v):
   g=np.zeros(u.shape+(3,));g[...,ax]=sgn;g[...,axU]=u;g[...,axV]=v
   a=g/np.sum(abs(g)**power,axis=-1,keepdims=True)**(1/power)
   if tuft:
    x,z=a[...,0],a[...,2];front=np.maximum(0,-a[...,1])**10
    d=np.exp(-5.5*(x*x+z*z))*.43+np.exp(-3.3*(x*x+z*z))*.090*np.exp(-19*np.minimum((x*.94-z)**2,(x*.94+z)**2))
    a[...,1]+=d*front*tuft
   return a
  raw=pos(uu,vv);px=(pos(uu+.0001,vv)-pos(uu-.0001,vv))*sz;py=(pos(uu,vv+.0001)-pos(uu,vv-.0001))*sz
  nr=norm(np.cross(px,py));outward=sgn*nr[...,ax].mean()
  if outward<0:nr=-nr
  w=(raw*sz)@rot.T+ctr
  n0=sum(len(x) for x in V);V.append(w.reshape(-1,3));N.append((nr@rot.T).reshape(-1,3));U.append((raw*.5+.5 if mat==3 else w).reshape(-1,3))
  idx=np.arange((D+1)**2).reshape(D+1,D+1)+n0
  aa=idx[:-1,:-1].ravel();bb=idx[:-1,1:].ravel();cc=idx[1:,1:].ravel();dd=idx[1:,:-1].ravel()
  if outward<0:bb,dd=dd,bb
  T.extend([np.stack([aa,bb,cc],1),np.stack([cc,dd,aa],1)])
 return _mesh(name,np.concatenate(V),np.concatenate(N),np.concatenate(U),np.concatenate(T),col,mat)
def tube(name,points,r,col,mat=4,n=8,rad2=None):
 pts=_array(points); V=[];N=[];T=[]
 if np.linalg.norm(pts[0]-pts[-1])<1e-10:closed=True;pts=pts[:-1]
 else:closed=False
 for j,p in enumerate(pts):
  t=norm(pts[(j+1)%len(pts)]-pts[(j-1)%len(pts)]) if closed or 0<j<len(pts)-1 else norm(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)])
  guide=np.array([0.,1.,0.]) if abs(t[1])<.89 else np.array([1.,0.,0.])
  ax=norm(np.cross(t,guide)); ay=norm(np.cross(t,ax));angles=np.arange(n)*2*np.pi/n
  rr=r+(rad2-r)*j/max(1,len(pts)-1) if rad2 is not None else r
  normals=np.cos(angles[:,None])*ax+np.sin(angles[:,None])*ay
  N.extend(normals);V.extend(p+normals*rr)
  if j or closed:
   h=(j-1)%len(pts)
   for k in range(n):
    a=h*n+k;b=h*n+(k+1)%n;c=j*n+(k+1)%n;d=j*n+k;T.extend([[a,b,c],[a,c,d]])
 if not closed:
  for j in [0,len(pts)-1]:
   for k in range(1,n-1):T.append([j*n+(k+1),j*n+k,j*n] if j==0 else [j*n,j*n+k,j*n+k+1])
 return _mesh(name,V,N,V,T,col,mat)
def loop(name,ctr,half,axes,col,r=.0014,p=5,N=72):
 theta=np.linspace(0,2*np.pi,N+1); c=np.cos(theta);s=np.sin(theta)
 P=np.ones((N+1,3))*ctr;P[:,axes[0]]+=half[0]*np.sign(c)*abs(c)**(2/p);P[:,axes[1]]+=half[1]*np.sign(s)*abs(s)**(2/p)
 return tube(name,P,r,col,4,6)
@lru_cache(maxsize=1)
def master():
 M={};S=[];D=[];P=[]
 def sb(n,c,sz,col=CLOTH,p=7,m=1,d=8,**kw):S.append(box(n,c,sz,col,p,m,d,**kw))
 # plinth and tapering turned cedar feet. Negative y faces the camera.
 for i,x in enumerate([-.437,.437]):
  for j,y in enumerate([-.007,.312]):
   foot=np.array([x,y,.002]); stem=np.array([x*.981,y+.001,.069]);S.append(tube(f'foot_{i}{j}',[foot,stem],.0135,CEDAR,2,16,.023));S.append(tube(f'foot_brass_{i}{j}',[foot,foot+[0,0,.010]],.014,BRASS,4,18,.0148))
 sb('shadow_sole',(0,.154,.068),(.943,.342,.036),(61,40,37),9,2)
 sb('cedar_plinth',(0,.149,.091),(.969,.357,.053),CEDAR,10,2)
 sb('lower_moulding',(0,.149,.117),(.972,.362,.010),MID,11,2,4)
 sb('seat_apron',(0,.146,.151),(.958,.350,.085),CLOTH,7)
 sb('back_shell',(0,.296,.272),(.924,.095,.291),(29,94,94),5,1,12,tilt=-.055)
 for i,x in enumerate([-.273,0,.273]):
  sb(f'tuft_back_{i}',(x,.248,.310),(.286,.108,.207),LIGHT,5.1,1,12,tuft=.70,tilt=-.065)
  sb(f'tuft_button_{i}',(x,.214,.310),(.014,.008,.013),(110,108,72),2,4,5)
 for i,x in enumerate([-.200,.200]):
  sb(f'seat_pad_{i}',(x,.112,.207),(.404,.289,.057),LIGHT,7,1,12)
  S.append(loop(f'seat_welt_{i}',(x,.112,.202),(.2015,.144),[0,1],(98,151,133),.0018,7))
 for i,side in enumerate([-1.,1.]):
  x=side*.447
  sb(f'side_base_{i}',(x,.145,.189),(.098,.340,.171),(29,93,92),8)
  sb(f'rolled_arm_{i}',(x,.147,.278),(.113,.354,.096),(43,112,105),4.8,1,12)
  S.append(loop(f'arm_front_welt_{i}',(x,-.024,.277),(.045,.037),[0,2],PIPING,.0018,4.5))
  sb(f'arm_stud_{i}',(x,-.032,.276),(.012,.010,.012),BRASS,2,4,5)
  for j in range(11):
   sb(f'side_stud_{i}_{j}',(side*.495,.01+j*.024,.198),(.004,.005,.005),BRASS,2,4,3)
  hx=side*.446
  S.append(tube(f'grip_{i}',[(hx-.031,-.020,.095),(hx-.031,-.054,.095),(hx-.027,-.060,.095),(hx+.027,-.060,.095),(hx+.031,-.054,.095),(hx+.031,-.020,.095)],.0038,BRASSEDGE,4,10))
 for i in range(-14,15):
  x=i*.026
  S.append(tube(f'cedar_diamond_{i}',[(x-.0095,-.030,.090),(x,-.030,.0952),(x+.0095,-.030,.090),(x,-.030,.0848),(x-.0095,-.030,.090)],.00075,BRASS,4,5))
 # Dolly transverse cedar slats, double crossbars, wheel tyres with inset axles.
 D.append(box('dolly_frame',(0,.132,.103),(.973,.282,.041),METAL,9,4,7))
 for i in range(9):
  x=(i-4)*.110
  D.append(box(f'dolly_slat_{i}',(x,.132,.137),(.107,.299,.042),[CEDAR,MID,(140,82,48)][i%3],9,2))
  for y in [.014,.249]:
   D.append(box(f'screw_{i}_{y}',(x,y,.1578),(.009,.009,.003),(152,129,88),2,4,3))
 for xx in [-.373,.373]:
  for yy in [.007,.259]:
   D.append(box(f'wheel_bracket_{xx}_{yy}',(xx,yy,.081),(.061,.036,.053),(102,99,82),7,4))
   D.append(tube(f'castor_tyre_{xx}_{yy}',[(xx,yy-.018,.046),(xx,yy+.018,.046)],.046,(37,57,65),4,32))
   for sy in [-1,1]:
    D.append(tube(f'castor_hub_{xx}_{yy}_{sy}',[(xx,yy+sy*.0183,.046),(xx,yy+sy*.020,.046)],.025,(70,89,89),4,20))
    D.append(tube(f'castor_pin_{xx}_{yy}_{sy}',[(xx,yy+sy*.0201,.046),(xx,yy+sy*.0225,.046)],.0095,BRASS,4,16))
 for xx in [-.49,.49]:
  D.append(box(f'handle_{xx}',(xx,.132,.118),(.020,.290,.050),BRASS,8,4,6))
 # Native loose cushion is one unit across. Scale this as a group to fit sofa.
 P.append(box('kilim_envelope',(0,0,.343),(.94,.29,.624),(206,104,48),4.3,3,20,twist=-.085))
 P.append(loop('kilim_braided_edge',(0,-.052,.343),(.463,.305),[0,2],(240,175,91),.008,4.3))
 for k,(xx,zz) in enumerate([(-.41,.09),(.40,.09),(-.42,.603),(.412,.594)]):
  for j in [-1,0,1]:
   P.append(tube(f'kilim_tassel_{k}_{j}',[(xx,-.048,zz),(xx+(.024+.005*j)*np.sign(xx),-.051,zz+.018*np.sign(zz-.34)),(xx+(.045+.006*j)*np.sign(xx),-.057,zz+.012*np.sign(zz-.34)+.006*j)],.0038,(232,166,77),4,5))
 M['sofa']=S;M['dolly']=D;M['cushion']=P
 return M
FIT=.176
@lru_cache(maxsize=8)
def objects(kind,cushion_visible=True,legs=True):
 m=master(); items=m[kind]
 if kind=='sofa':
  items=[i for i in items if legs or not i[0].startswith('foot')]
  if cushion_visible:
   for n,v,nor,uv,tri,color,mat in m['cushion']:
    pos=v*FIT+np.array([-.268,.110,.215]);items.append(('loose_'+n,pos,nor,uv if mat==3 else pos,tri,color,mat))
 return items
