"""Original Blender data-only assembly. Source files read-only, output must not exist."""
import bpy,sys,numpy as np,hashlib,json,time,resource,os
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
t0=time.monotonic()
P=Path(__file__).resolve().parent
T,maps,out=map(lambda x:Path(x).resolve(),sys.argv[sys.argv.index('--')+1:])
assert bpy.app.background and bpy.app.version[:3]==(4,3,2)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(T)=='5282312a3b9903c4979a59693ec20ddb5dc73883191dccfa61e47c717ca26f20'
pins=json.loads((P/'pins.json').read_text())
assets=json.loads((P/'maps.json').read_text())
for path,sha in assets.items(): assert digest(maps/Path(path).name)==sha
out.mkdir(exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(T),link=False) as (a,b):b.scenes=['Scene.001']
s=b.scenes[0]
assert not bpy.data.texts and not bpy.data.armatures and all(not o.library for o in s.objects)
for im in bpy.data.images:
 if im.source=='FILE' and not im.packed_file:
  name=Path(im.filepath).name
  assert 'input/derived_maps/'+name in assets
  im.filepath='//input/derived_maps/'+name
h=s.objects['AMIN V4 | original likeness sculpt on CC0 Vitruvian']
m=h.data
assert len(m.vertices)==37436 and len(m.uv_layers)==7 and len(m.shape_keys.key_blocks)==2
def co(data):
 a=np.empty(3*len(data),np.float32)
 data.foreach_get('co',a)
 return a.reshape(-1,3)
X=co(m.shape_keys.key_blocks[0].data)
Z=co(m.shape_keys.key_blocks[1].data)
assert m.shape_keys.key_blocks[1].value==1
m.calc_loop_triangles()
tris=np.array([t.vertices[:] for t in m.loop_triangles if m.polygons[t.polygon_index].material_index==4],np.int32)
tree=BVHTree.FromPolygons(Z.tolist(),tris.tolist(),all_triangles=True)
grooms=[s.objects['AMIN V5 | independent root-bound fine brow fibres '+str(i)]for i in (0,1)]+[s.objects['AMIN V4 | actual fine rooted jaw stubble']]
groups=[]
for obj in grooms:
 assert obj.data.shape_keys is None and not obj.parent and all(sp.type=='POLY' for sp in obj.data.splines)
 basis=obj.shape_key_add(name='Basis',from_mix=False)
 V=co(basis.data)
 nearest=[tree.find_nearest(Vector(v))for v in V]
 ix=tris[[q[2]for q in nearest]]
 # Barycentric skin displacement at the nearest triangle, preserving rest offsets.
 a,b,c=Z[ix].astype(float).transpose((1,0,2))
 r=np.array([tuple(q[0]) for q in nearest])-a
 b-=a;c-=a
 dot=lambda a,b:np.sum(a*b,axis=1)
 u,v,w=dot(b,b),dot(b,c),dot(c,c)
 den=u*w-v*v
 assert min(den)>1e-20
 k=(w*dot(r,b)-v*dot(r,c))/den
 j=(u*dot(r,c)-v*dot(r,b))/den
 weights=np.column_stack((1-k-j,k,j))
 assert abs(weights).max()<1.01
 groups.append((obj,V,ix,weights))
 print('ATTACH',obj.name,len(V),np.round(np.percentile([q[3]*1000 for q in nearest],[50,95,100]),4),flush=True)
loaded=time.monotonic()
keys={};witness={}
for name,blob,sha,size in pins:
 path=P/'data'/(name+'.npz')
 assert digest(path)==sha and path.stat().st_size==size
 with np.load(path,allow_pickle=False) as f:
  i,delta=f['idx'],f['delta']
  assert len(set(i))==len(i) and max(i)<len(X) and Z[i,2].min()>1.47 and np.isfinite(delta).all() and np.abs(delta).max()<.03
 D=np.zeros_like(X)
 D[i]=delta
 displacement=[float(np.linalg.norm(delta,axis=1).max()*1000)]
 def add(o,basis,off,alias):
  key=o.shape_key_add(name=name,from_mix=False)
  key.data.foreach_set('co',np.ascontiguousarray(basis+off,dtype=np.float32).reshape(-1))
  key.value=0
  keys[alias]={'object':o.name,'key':key.name}
 add(h,X,D,name)
 for n,(ob,V,ix,W) in enumerate(groups):
  off=np.sum(D[ix]*W[:,:,None],axis=1)
  displacement.append(float(np.linalg.norm(off,axis=1).max()*1000))
  add(ob,V,off,name+'__'+str(n))
 witness[name]={'vertices':len(i),'max_mm_head_brow0_brow1_stubble':displacement}
built=time.monotonic()
# Only portrait framing changes. Restore ortho_scale=.54 and original aim 1.53 for standard V6.
cam=s.camera
cam.data.ortho_scale=.34
cam.location=(0,-.78,1.605)
cam.rotation_euler=(Vector((0,.004,1.605))-cam.location).to_track_quat('-Z','Y').to_euler()
s.cycles.use_denoising=False
s.render.filepath='//internal-preview.png'
source=out/'Amin-V6-expression-study-HOLD.blend'
bpy.data.libraries.write(str(source),{s},path_remap='NONE',fake_user=True,compress=True)
manifest=dict(source=source.name,sha256=digest(source),scene=s.name,assets=assets,camera=cam.name,orbit=dict(center=[0,0,0],radius=.78,z=1.605,aim=[0,.004,1.605]),offsets={},ramps={},keys=keys,garment=dict(body=h.name,garments=['AMIN V6 | tailored CC0 polo'],excluded_materials=[]))
(out/'manifest.json').write_text(json.dumps(manifest,indent=2))
report=dict(verify_load_attach_s=loaded-t0,add_keys_s=built-loaded,write_hash_s=time.monotonic()-built,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,witness=witness)
(out/'build.json').write_text(json.dumps(report,indent=2))
print('TIMES',report,flush=True)

