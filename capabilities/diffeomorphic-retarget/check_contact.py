import bpy,json
from pathlib import Path
from mathutils import Vector
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
shoe=next(o for o in scene.objects if o.type=='MESH' and 'shoe volume fitting' in o.name)
results=[]
for f in range(60,108):
 scene.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
 o=shoe.evaluated_get(dg);m=o.to_mesh()
 a=[o.matrix_world @ v.co for v in m.vertices]
 foot={s:rig.matrix_world @ rig.pose.bones['foot.'+s].head for s in ('L','R')}
 groups={s:[] for s in ('L','R')}
 for v in a:
  groups[min(foot,key=lambda s:(v-foot[s]).length_squared)].append(v)
 out={'frame':f,'evaluated_vertices':len(a)}
 for s,pts in groups.items():
  # low percentile for a rough contact witness, not a validated sole landmark.
  low=sorted(pts,key=lambda v:v.z)[:max(1,len(pts)//10)]
  out[s]={'min_z':min(p.z for p in pts),'mean_low':list(sum(low,Vector((0,0,0)))/len(low))}
 o.to_mesh_clear();results.append(out)
Path('neutral-sole-check.json').write_text(json.dumps(results,indent=2))
for s in ('L','R'):
 print(s,'min/max evaluated shoe heights',min(x[s]['min_z'] for x in results),max(x[s]['min_z'] for x in results))
