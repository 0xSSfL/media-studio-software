"""Private Amin V5 still review only. No scene writes. Run from Blender background."""
import bpy, hashlib, json, math, os, resource, sys, time
from pathlib import Path
from mathutils import Vector

clock = time.monotonic
begin = clock()
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

if not bpy.app.background or bpy.app.version[:3] != (4, 3, 2):
    raise RuntimeError("Requires Blender 4.3.2 background")
source, mode, queue, target = sys.argv[sys.argv.index("--")+1:]
if mode not in ("cold", "keep", "draft"):
    raise ValueError("Expected cold (rebuild), keep (exact candidate), draft (UDIM preview)")
src, out = Path(source).resolve(), Path(target).absolute()
digest = "bfe9040374310f377d0721d1f2b151dfa1dc3c1b6cf6c9f66233d3ff4581c240"
if sha(src) != digest:
    raise ValueError("Only exact combined V5 supported")
maps = json.loads((Path(__file__).with_name("maps.json")).read_text())
for name, checksum in maps.items():
    if sha(src.parent.parent/"input"/"derived_maps"/name) != checksum:
        raise ValueError("Incorrect map " + name)
jobs = json.loads(Path(queue).read_text())
if not isinstance(jobs, list) or not 1 <= len(jobs) <= 24:
    raise ValueError("Expected 1 to 24 incremental still jobs")
limits = {"view_deg":(-70,70), "cap_gain":(.25,1.5), "collar_mm":(-8,8), "identity":(0,1)}
for spec in jobs:
    if type(spec) != dict: raise TypeError("Expected object")
    for k,v in spec.items():
        lo,hi = limits[k]
        if type(v) not in (float,int) or not lo <= v <= hi: raise ValueError(k)
out.mkdir(exist_ok=False)
verified = clock()
# Append the Scene as data to avoid evaluating a second, heavy viewport graph.
with bpy.data.libraries.load(str(src),link=False) as (a,b):
    b.scenes = ['Scene']
s = b.scenes[0]
h = s.objects['AMIN V4 | original likeness sculpt on CC0 Vitruvian']
key = h.data.shape_keys.key_blocks["AMIN V4 original identity sculpt"]
collar = s.objects['AMIN V5 day polo | Amin body | sewn polo fold collar']
z0 = collar.location.z
cap = bpy.data.materials['Amin weathered rust cotton twill']
ramp = cap.node_tree.nodes['Color Ramp'].color_ramp
rgb = [tuple(e.color) for e in ramp.elements]
uv = h.data.uv_layers
if len(uv)!=7 or uv.active.name!="VitruvianUV.UDIM" or not uv.active.active_render:
    raise ValueError("Unexpected UV channels")
if len(h.data.vertices)!=37436 or key.value!=1 or len(s.objects['AMIN V5 day cap | retained visible native area-root curls'].data.curves)!=10850:
    raise ValueError("Unexpected mesh or groom")
if (any(Path(lib.filepath).resolve()!=src for lib in bpy.data.libraries)
        or any(ob.library or ob.data.library for ob in s.objects)
        or bpy.data.texts or bpy.data.armatures):
    raise ValueError("Unexpected dependencies")
if mode=="draft":
    for name in [u.name for u in uv if not u.active_render]:
        uv.remove(uv[name])
r=s.render
r.engine='CYCLES'
r.threads_mode='FIXED'
r.threads=4
r.resolution_x=r.resolution_y=640
r.resolution_percentage=50
s.cycles.samples=8
s.cycles.device='CPU'
r.use_persistent_data = mode!="cold"
cam=s.camera
def apply(spec):
    if 'view_deg' in spec:
        a = math.radians(spec['view_deg'])
        cam.location=(.78*math.sin(a),-.78*math.cos(a),1.606)
        cam.rotation_euler=(Vector((0,.004,1.586))-cam.location).to_track_quat('-Z','Y').to_euler()
    if 'cap_gain' in spec:
        for e,c in zip(ramp.elements,rgb):
            e.color=(*(v*spec['cap_gain'] for v in c[:3]),c[3])
    if 'collar_mm' in spec:
        collar.location.z = z0+spec['collar_mm']*.001
    if 'identity' in spec:
        key.value=spec['identity']
def emit(**data):
    row=dict(mode=mode, peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, **data)
    print("V5",json.dumps(row),flush=True)
    with (out/"timings.jsonl").open("a") as f: print(json.dumps(row),file=f)
emit(verified_s=verified-begin,load_s=clock()-verified,uv=len(uv),source=digest)
for i,spec in enumerate(jobs):
    t=clock()
    apply(spec)
    path=out/f"{i:02d}.png"
    r.filepath=str(path)
    start=clock()
    if 'FINISHED' not in bpy.ops.render.render(scene=s.name,write_still=True):
        raise RuntimeError("Render cancelled")
    end=clock()
    emit(i=i, edit=spec, apply_s=start-t, render_s=end-start, png_sha=sha(path))
if sha(src)!=digest: raise ValueError("Source mismatch after run")

