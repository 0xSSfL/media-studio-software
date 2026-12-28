"""Run with factory-startup background Blender. Source is never saved."""
import bpy,sys,json,time,math,resource,os,fcntl,contextlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contract import load,digest,validate_queue
start=time.monotonic()
root,manifest,queue,mode,target=sys.argv[sys.argv.index('--')+1:]
if not bpy.app.background or bpy.app.version[:3]!=(4,3,2):raise RuntimeError('requires Blender 4.3.2 background')
if mode not in ('cold','keep','draft','fit','live'):raise ValueError('mode')
live_dir=Path(queue).resolve(strict=True) if mode=='live' else None
if live_dir is not None and (not live_dir.is_dir() or not (live_dir/'initial.json').is_file()):raise ValueError('live requires directory + initial.json')
m,q,src,assets=load(root,manifest,live_dir/'initial.json' if live_dir else queue)
out=Path(target).resolve()
if out.exists():raise FileExistsError(out)
# No opening second evaluated viewport; remove startup objects to avoid name collisions.
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(src),link=False) as (a,b):
    if m['scene'] not in a.scenes:raise ValueError('scene missing')
    b.scenes=[m['scene']]
s=b.scenes[0]
if bpy.data.texts or any(o.library or (o.data and o.data.library) for o in s.objects) or any(Path(l.filepath).resolve()!=src for l in bpy.data.libraries):raise ValueError('external linked/scripted data')
if any(i.source not in ('FILE','GENERATED','VIEWER') for i in bpy.data.images):raise ValueError('unsupported image source')
for i in bpy.data.images:
    if i.source!='FILE' or i.packed_file:continue
    p=Path(bpy.path.abspath(i.filepath,start=str(src.parent))).resolve(strict=True)
    if str(p) not in assets: raise ValueError('unlisted image: '+i.name)
    i.filepath=str(p)
for o in s.objects:
    if o.animation_data and o.animation_data.drivers: raise ValueError('drivers unsupported')
if any(x.animation_data and x.animation_data.drivers for x in list(bpy.data.materials)+list(bpy.data.shape_keys)):raise ValueError('drivers unsupported')
cam=s.objects[m['camera']]
if cam.type!='CAMERA' or cam!=s.camera:raise ValueError('camera mismatch')
offsets={a:(s.objects[v['object']],v['axis']) for a,v in m['offsets'].items()}
ramps={a:bpy.data.materials[v['material']].node_tree.nodes[v['node']].color_ramp for a,v in m['ramps'].items()}
keys={a:s.objects[v['object']].data.shape_keys.key_blocks[v['key']] for a,v in m['keys'].items()}
base_offsets={a:o.location[k] for a,(o,k) in offsets.items()}
base_ramps={a:[tuple(e.color) for e in r.elements] for a,r in ramps.items()}
def receipt(row):
    row.update(source=m['sha256'], mode=mode, peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    with (out/'timings.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
out.mkdir(parents=False,exist_ok=False)
receipt({'load_s':time.monotonic()-start})
if mode=='fit':
    g=m['garment']
    if g is None:raise ValueError('no garment configuration')
    body=s.objects[g['body']]
    def surface(obj,exclusions):
        if obj.type!='MESH' or obj.parent or obj.constraints or (obj.animation_data and (obj.animation_data.action or obj.animation_data.drivers or obj.animation_data.nla_tracks)):raise ValueError('cage fit requires simple static mesh')
        if any(x.type not in {'SUBSURF','SOLIDIFY'} for x in obj.modifiers):raise ValueError('unsupported modifier')
        mesh=obj.data
        # Use actual selected linear shape weights (relative shape keys).
        if mesh.shape_keys:
            if not mesh.shape_keys.use_relative:raise ValueError('absolute keys unsupported')
            basis=mesh.shape_keys.reference_key
            verts=[x.co.copy() for x in basis.data]
            for key in mesh.shape_keys.key_blocks:
                if key==basis or not key.value:continue
                if key.vertex_group or key.relative_key!=basis:raise ValueError('complex shape unsupported')
                for n,x in enumerate(key.data):verts[n]+=(x.co-basis.data[n].co)*key.value
        else: verts=[x.co.copy() for x in mesh.vertices]
        pts=[obj.matrix_basis@v for v in verts]
        mesh.calc_loop_triangles()
        tris=[(tuple(t.vertices),t.polygon_index) for t in mesh.loop_triangles if mesh.polygons[t.polygon_index].material_index not in exclusions]
        return BVHTree.FromPolygons(pts,[t[0] for t in tris],all_triangles=True),tris
    bt,bi=surface(body,g['excluded_materials'])
    for n in g['garments']:
        gt,gi=surface(s.objects[n],[])
        pairs=bt.overlap(gt)
        receipt({'garment':n,'triangle_pairs':len(pairs),'garment_indices':sorted({gi[j][1] for _,j in pairs}),'body_indices':sorted({bi[i][1] for i,_ in pairs})})
else:
    r=s.render;r.engine='CYCLES';r.threads_mode='FIXED';r.threads=2
    r.resolution_x=r.resolution_y=640;r.resolution_percentage=50 if mode!='draft' else 37
    s.cycles.samples=8 if mode!='draft' else 4;s.cycles.device='CPU';r.use_persistent_data=mode!='cold'
    # This exact background CPU build does not supply OIDN. All output
    # modes here are previews; never apply these settings to source/final files.
    original_denoise = bool(s.cycles.use_denoising)
    s.cycles.use_denoising = False
    receipt({'preview_only': True, 'denoise_source': original_denoise,
             'denoise_effective': bool(s.cycles.use_denoising),
             'denoise_reason': 'Blender 4.3.2 cloud CPU preview; built-in OIDN unavailable'})
    r.image_settings.file_format='PNG';r.image_settings.color_mode='RGBA'
    def jobs():
        for j in q:yield j
        if live_dir is None:return
        # Atomic rename of each data-only numbered JSON file; no code/server/network.
        # The next filename always equals the total completed count.
        n=len(q)
        while n<24:
            deadline=time.monotonic()+90
            p=live_dir/f'{n:02d}.json'
            while not p.exists():
                if (live_dir/'STOP').exists() or time.monotonic()>=deadline:return
                time.sleep(.2)
            if p.is_symlink() or not p.is_file() or p.stat().st_size>8192:raise ValueError('unsafe live job')
            job=json.loads(p.read_text())
            validate_queue(m,[job])
            yield job
            n+=1
    for n,j in enumerate(jobs()):
        t=time.monotonic()
        if 'view_deg' in j:
            o=m['orbit'];a=math.radians(j['view_deg'])
            cam.location=Vector(o['center'])+Vector((o['radius']*math.sin(a),-o['radius']*math.cos(a),o['z']))
            cam.rotation_euler=(Vector(o['aim'])-cam.location).to_track_quat('-Z','Y').to_euler()
        for a,v in j.get('offset_mm',{}).items():
            obj,k=offsets[a];obj.location[k]=base_offsets[a]+v*.001
        for a,v in j.get('ramp_gain',{}).items():
            for e,c in zip(ramps[a].elements,base_ramps[a]):e.color=(*(v*x for x in c[:3]),c[3])
        for a,v in j.get('shape',{}).items():keys[a].value=v
        p=out/f'{n:02d}.png';r.filepath=str(p)
        render=time.monotonic()
        lock=os.environ.get('HOUMA_RENDER_LOCK') if mode=='live' else None
        with (open(lock,'a') if lock else contextlib.nullcontext()) as fp:
            if fp is not None:
                deadline=time.monotonic()+120
                while True:
                    try:
                        fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB);break
                    except BlockingIOError:
                        if (live_dir/'STOP').exists() or time.monotonic()>=deadline:raise RuntimeError('render lock wait ended')
                        time.sleep(.2)
            render_start=time.monotonic()
            if 'FINISHED' not in bpy.ops.render.render(scene=s.name,write_still=True):raise RuntimeError('render cancelled')
        receipt({'i':n,'edit':j,'apply_s':render-t,'lock_wait_s':render_start-render,'render_s':time.monotonic()-render_start,'png_sha':digest(p)})
if digest(src)!=m['sha256'] or any(digest(Path(p))!=h for p,h in assets.items()):raise ValueError('source changed')
