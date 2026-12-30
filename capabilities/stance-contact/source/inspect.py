import bpy,json,hashlib,math
from mathutils import Vector
from pathlib import Path
P=Path(__file__).resolve().parents[1]
s=bpy.context.scene;r=next(o for o in s.objects if o.type=='ARMATURE');shoe=next(o for o in s.objects if o.type=='MESH' and 'shoe volume fitting' in o.name)
def evaluated():
 o=shoe.evaluated_get(bpy.context.evaluated_depsgraph_get());m=o.to_mesh();co=[tuple(o.matrix_world @ v.co) for v in m.vertices];edges=[tuple(e.vertices) for e in m.edges];o.to_mesh_clear();return co,edges
s.frame_set(0);co,edges=evaluated()
graph=[[] for i in co]
for a,b in edges:graph[a].append(b);graph[b].append(a)
unseen=set(range(len(co)));groups=[]
while unseen:
 st=[unseen.pop()];g=[]
 while st:
  i=st.pop();g.append(i)
  for j in graph[i]:
   if j in unseen:unseen.remove(j);st.append(j)
 groups.append(g)
print('COMPONENTS',[(len(g),tuple(sum(co[i][k] for i in g)/len(g) for k in range(3))) for g in sorted(groups,key=len,reverse=True)[:20]],flush=True)
for side in 'LR':
 print('BONES',side,[(n,tuple(r.pose.bones[n].head),tuple(r.pose.bones[n].tail),r.pose.bones[n].rotation_mode) for n in [f'upperleg01.{side}',f'upperleg02.{side}',f'lowerleg01.{side}',f'lowerleg02.{side}',f'foot.{side}',f'toe1-1.{side}']],flush=True)
res=[];topo=hashlib.sha256(str(edges).encode()).hexdigest()
for f in range(60,108):
 s.frame_set(f);q,e=evaluated();assert hashlib.sha256(str(e).encode()).hexdigest()==topo
 res.append({'frame':f,'coords':q,'bones':{n:[tuple(r.pose.bones[n].head),tuple(r.pose.bones[n].tail)] for n in [f'{k}.{side}' for k in ['upperleg01','upperleg02','lowerleg01','lowerleg02','foot','toe1-1'] for side in 'LR']}})
(P/'evidence'/'SOURCE-SHOE-TRACK.json').write_text(json.dumps({'neutral':co,'groups':groups,'topology_sha256':topo,'frames':res}))
