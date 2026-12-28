import bpy,math,json,numpy as np
from mathutils import Vector as V,Matrix as M,Quaternion as Q
from math import radians as rad,sin,cos,pi
s=bpy.context.scene;obs=s.objects;r=obs['Amin standard 163-bone editable fit'];B=r.pose.bones
skin=obs['Amin visible uncovered skin fitting'];pants=obs['Amin fitted charcoal denim outer shell'];top=obs['Amin fitted short sleeve polo outer shell']
phone=obs['PHONE_PROP_ROOT_PICKUP'];screen=obs['Phone visible screen'];label=obs['ALARM_STATUS_EDITABLE']
socks=[obs['MORNING_NATIVE_SOCK_'+x] for x in 'LR']
def fset(t):s.frame_set(int(t),subframe=t-int(t))
def xyz(o,base=None):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=e.data.vertices
 x=np.empty(3*len(p),np.float32);p.foreach_get('co',x)
 m=np.array(e.matrix_world if base==None else base.inverted()@e.matrix_world)
 return x.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def bed(v):
 return np.min(np.max(np.maximum(v-[-.48,1.36,.52],[-1.50,-.64,.29]-v),axis=1))
def fmt(v):return np.round(np.array(v),4).tolist()
def fast(oo):
 for o in obs:
  if o.type in ('MESH','CURVE') and o not in oo:o.hide_viewport=True
def basep(n):return r.data.bones[n].head_local.copy()
def baset(n):return r.data.bones[n].tail_local.copy()
def basis(x,y):
 x=V(x).normalized();z=x.cross(V(y)).normalized();return M((x,z.cross(x),z)).transposed().to_quaternion()
X=V((1,0,0));Y=V((0,1,0));Z=V((0,0,1))
def handq(side):
 suf='.'+side
 return basis(baset('finger3-3'+suf)-basep('wrist'+suf),basep('finger5-1'+suf)-basep('finger2-1'+suf))
