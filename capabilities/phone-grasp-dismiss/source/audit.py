import sys,os
sys.path.insert(0,'.')
from common import *
from mathutils.bvhtree import BVHTree as Tree
case=obs['Phone case'];bedobj=obs['MATTRESS_SLEEP_SUPPORT'];plinth=obs['Bed wood platform'];floor=obs['BEDROOM_GROUND_SUPPORT_Z0']
stand=[ob for ob in obs if ob.name.startswith('Dock |')]
fast([skin,pants,top,*socks,screen,label,case,bedobj,plinth,floor,*stand])
def geom(ob,base=None):
 m=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
 m.calc_loop_triangles();a=np.empty(len(m.loop_triangles)*3,dtype='int32');m.loop_triangles.foreach_get('vertices',a)
 return a.reshape(-1,3)
def tree(o,base=None):
 return Tree.FromPolygons(xyz(o,base),geom(o),all_triangles=True)
def submesh(v,tri,mask):
 ids=tri[mask[tri].any(axis=1)]
 if len(ids)==0:return None
 pts,inv=np.unique(ids.ravel(),return_inverse=True)
 return Tree.FromPolygons(v[pts],inv.reshape(-1,3),all_triangles=True)
def overlap(a,b):return len(a.overlap(b)) if a and b else 0
def bvh_checks(v,w,a,world,t):
 out={'sockFloor':0,'sockBed':0,'sockWood':0,'gripScreen':0,'gripCase':0,'skinDock':0}
 for i,vs in enumerate((v,w)):
  so=Tree.FromPolygons(vs,foots[i],all_triangles=True)
  for tar,m in zip(['sockFloor','sockBed','sockWood'],static):out[tar]+=overlap(so,m)
 if t>=341:
  hand=submesh(a,faces,(np.abs(a)<[.065,.115,.060]).all(axis=1))
  for name,ob in zip(['gripScreen','gripCase'],propob):out[name]=overlap(hand,ob)
  if t<401:
   handworld=submesh(world,faces,(np.abs(world-[-.08,.91,.54])<[.12,.13,.085]).all(axis=1))
   out['skinDock']=sum(overlap(handworld,b) for b in docks)
 return out

def box(v,lo,hi):
 return np.min(np.max(np.maximum(v-hi,lo-v),axis=1),initial=99)
def frame(t):
 fset(t)
 xyzs=xyz(skin);a=xyzs @ np.array(phone.matrix_world.inverted())[:3,:3].T+np.array(phone.matrix_world.inverted())[:3,3]
 p=xyz(pants);q=xyz(top)
 v,w=[xyz(o) for o in socks]
 def scan(k,minimum=False,cut=False):
  pts=a[k];sel=pts[(abs(pts[:,0])<(.033 if cut else .0375))&(abs(pts[:,1])<(.0695 if cut else .0775))]
  return (np.min(sel[:,2],initial=.5)-.01625 if minimum else .002-np.max(sel[:,2],initial=-.5))
 both=np.vstack((xyzs,p,q,v,w))
 err=dict(footL=np.min(v[:,2]),footR=np.min(w[:,2]),sockbed=min(bed(v),bed(w)),seat=bed(p),skinbed=bed(xyzs),shirtbed=bed(q),table=box(both,[-.39,.86,.4525],[.15,1.38,.5075]),case=box(a,[-.0375,-.0775,.002],[.0375,.0775,.014]),glass=box(a,[-.033,-.0695,.01375],[.033,.0695,.01625]),Lthumb=scan(thumb,True,True),Lback=scan(back),Rindex=scan(index,True,True),brace=bed(xyzs[back]),otherbed=bed(xyzs[other]),stand=box(both,[-.133,.878,.5075],[-.042,.95,.568]))
 loc={n:fmt(B[n].head) for n in ['lowerleg01.L','lowerleg01.R','foot.L','foot.R','wrist.L','wrist.R','head','lowerarm01.L','lowerarm01.R','root']}
 loc.update(rel=fmt(phone.matrix_world.inverted()@B['wrist.L'].head),alarm=not label.hide_render)
 for name,ids in [('R',index),('L',thumb),('back',back)]:
  k=a[ids];k=k[(abs(k[:,0])<.033)&(abs(k[:,1])<.0695)]
  if len(k):loc[name]=fmt(k[(np.argmax if name=='back' else np.argmin)(k[:,2])])
 loc['bvh']=bvh_checks(v,w,a,xyzs,t)
 loc['camera']=s.camera.name
 loc['face_to_phone']=round(math.degrees(B['eye.L'].vector.angle(phone.matrix_world.translation-B['eye.L'].head)),4)
 loc['carry']=round(phone.constraints[0].influence,4)
 loc['phone']=fmt(phone.matrix_world.translation)
 loc['relMatrix']=np.array(phone.matrix_world.inverted()@B['wrist.L'].matrix).round(8).tolist()
 return dict(t=t,mm={n:round(float(d*1000),4) for n,d in err.items()},**loc)
fset(220)
ev=skin.evaluated_get(bpy.context.evaluated_depsgraph_get());gn={j:v.name for j,v in enumerate(ev.vertex_groups)}
g=[gn[max(v.groups,key=lambda u:u.weight).group] if v.groups else '' for v in ev.data.vertices]
thumb=np.where([n.startswith('finger1-') and n.endswith('.L') for n in g])[0];index=np.where([n.startswith('finger2-') and n.endswith('.R') for n in g])[0]
back=np.where([(n.startswith(('metacarpal','wrist','finger')) and not n.startswith('finger1-')) and n.endswith('.L') for n in g])[0]
other=np.where([n.startswith(('finger','metacarpal','wrist')) and n.endswith('.R') for n in g])[0]
faces=geom(skin);foots=[geom(o) for o in socks]
static=[tree(o) for o in [floor,bedobj,plinth]];docks=[tree(o) for o in stand];propob=[tree(o,phone.matrix_world) for o in [screen,case]]
fr=os.environ.get('QA','220:476:3')
frames=np.arange(*[float(v) for v in fr.split(':')]) if ':' in fr else list(map(float,fr.split()))
with open(os.environ.get('LOG','qa.ndjson'),'w') as out:
 for t in frames:
  row=frame(float(t));print(json.dumps(row),file=out,flush=True)
