"""Validate source preservation and orthographic front ray hits on the actual evaluated portrait skin."""
from pathlib import Path
import bpy,numpy as np,json,hashlib,sys,resource,time
from mathutils.bvhtree import BVHTree
from collections import Counter
P=Path(__file__).resolve().parent
T,folder=map(lambda x:Path(x).resolve(),sys.argv[sys.argv.index('--')+1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def fp(x):return hashlib.sha256(np.array(x).tobytes()).hexdigest()
def xyz(data):
 a=np.empty(3*len(data),np.float32);data.foreach_get('co',a);return a.reshape(-1,3)
def load(path):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 with bpy.data.libraries.load(str(path),link=False) as (x,y):y.scenes=['Scene.001']
 sc=y.scenes[0]
 assert not bpy.data.texts and not bpy.data.armatures and all(not o.library for o in sc.objects)
 ob=sc.objects['AMIN V4 | original likeness sculpt on CC0 Vitruvian']
 m=ob.data
 polo=sc.objects['AMIN V6 | tailored CC0 polo'].data
 hair=sc.objects['AMIN V5 day cap | retained visible native area-root curls'].data
 assert len(hair.curves)==10850 and len(m.uv_layers)==7
 f=dict(basis=fp(xyz(m.shape_keys.key_blocks[0].data)),identity=fp(xyz(m.shape_keys.key_blocks[1].data)),
  faces=fp([tuple(p.vertices) for p in m.polygons]),UV={u.name:fp([v.uv[:]for v in u.data])for u in m.uv_layers},
  hair=fp([v.position[:]for v in hair.points]),shirt=fp(xyz(polo.vertices)),shirt_faces=hashlib.sha256(repr([p.vertices[:]for p in polo.polygons]).encode()).hexdigest(),
  cap={o.name:fp(xyz(o.data.vertices)) for o in sc.objects if o.name.startswith('AMIN V5 day cap') and o.type=='MESH'})
 return sc,ob,f
assert sha(T)=='5282312a3b9903c4979a59693ec20ddb5dc73883191dccfa61e47c717ca26f20'
_,_,original=load(T)
manifest=json.loads((folder/'manifest.json').read_text())
current=folder/manifest['source']
assert sha(current)==manifest['sha256']
s,h,saved=load(current)
assert original==saved
keys=h.data.shape_keys.key_blocks
basis=xyz(keys[0].data)
for name,blob,digest,n in json.loads((P/'pins.json').read_text()):
 p=P/'data'/(name+'.npz')
 assert sha(p)==digest
 with np.load(p,allow_pickle=False)as data:
  ref=basis.copy();ref[data['idx']]+=data['delta']
  v=xyz(keys[name].data)
  assert np.array_equal(ref,v) and np.array_equal(v[basis[:,2]<1.47],basis[basis[:,2]<1.47])
assert all(sha(folder/k)==v for k,v in manifest['assets'].items())
print('EXACT',saved,flush=True)
# Additional geometry evidence. Count visible surfaces in 0.25 mm front-view grids, no lights or compositing.
bpy.context.window.scene=s
dg=bpy.context.evaluated_depsgraph_get()
jobs=json.loads((P/'jobs.json').read_text())
def counts(bvh,tri,lo,hi,z0,z1):
 c=Counter()
 for x in np.arange(lo,hi,.25):
  for z in np.arange(z0,z1,.25):
   hit=bvh.ray_cast((float(x/1000),-.25,float(z/1000)),(0.,1.,0.),.5)[2]
   c['none' if hit is None else str(tri[hit])]+=1
 return dict(c)
rows=[]
for i in (0,1,2,3,4,5):
 for alias,value in jobs[i]['shape'].items():
  spec=manifest['keys'][alias]
  s.objects[spec['object']].data.shape_keys.key_blocks[spec['key']].value=value
 dg.update()
 m=h.evaluated_get(dg).data
 m.calc_loop_triangles()
 tri=[q for q in m.loop_triangles if q.material_index in (0,1,2,3,4,7,8)]
 bvh=BVHTree.FromPolygons(xyz(m.vertices).tolist(),[q.vertices[:]for q in tri],all_triangles=True)
 mat=[q.material_index for q in tri]
 row=dict(pose=i,evaluated_vertices=len(m.vertices),left=counts(bvh,mat,10,56,1616,1651),right=counts(bvh,mat,-56,-10,1616,1651),mouth=counts(bvh,mat,-41,41,1530,1590))
 if i==0:
  polo=s.objects['AMIN V6 | tailored CC0 polo'].evaluated_get(dg).data
  polo.calc_loop_triangles()
  a=BVHTree.FromPolygons(xyz(m.vertices).tolist(),[q.vertices[:]for q in m.loop_triangles],all_triangles=True)
  b=BVHTree.FromPolygons(xyz(polo.vertices).tolist(),[q.vertices[:]for q in polo.loop_triangles],all_triangles=True)
  pairs=a.overlap(b)
  row['whole_body_garment']=[len(pairs),len({polo.loop_triangles[j].polygon_index for _,j in pairs})]
 rows.append(row)
 print('RAYS',row,flush=True)
with (P/'qa.json').open('x')as f:json.dump(dict(source=sha(T),study=sha(current),exact_original=saved,front_quarter_mm_counts=rows,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),f,indent=2)

