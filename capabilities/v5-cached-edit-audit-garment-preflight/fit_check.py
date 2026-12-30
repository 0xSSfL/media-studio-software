"""Blender 4.3.2, private V5 static audit. No image, model or mesh writes."""
import bpy, json, sys, hashlib, time, resource
from pathlib import Path
from mathutils.bvhtree import BVHTree
start=time.monotonic()
src, mode, dest=sys.argv[sys.argv.index("--")+1:]
src=Path(src).resolve()
digest="bfe9040374310f377d0721d1f2b151dfa1dc3c1b6cf6c9f66233d3ff4581c240"
if not bpy.app.background or bpy.app.version[:3]!=(4,3,2) or hashlib.sha256(src.read_bytes()).hexdigest()!=digest:
    raise RuntimeError("Only verified V5 in Blender 4.3.2 background")
if mode not in ("cage","evaluated"): raise ValueError(mode)
if Path(dest).exists(): raise FileExistsError(dest)
with bpy.data.libraries.load(str(src),link=False) as (a,b):
    b.scenes=["Scene"]
s=b.scenes[0]
body=s.objects["AMIN V4 | original likeness sculpt on CC0 Vitruvian"]
polo=s.objects["AMIN V5 day polo | Amin fitted short sleeve polo outer shell"]
collar=s.objects["AMIN V5 day polo | Amin body | sewn polo fold collar"]
objs=[body,polo,collar]
for o in objs:
    track=o.animation_data
    if o.parent or o.constraints or (track and (track.action or track.drivers or track.nla_tracks)) or o.library or o.hide_render:
        raise ValueError(o.name+" unexpected dependencies")
    for m in o.modifiers:
        if m.type not in {"SOLIDIFY","SUBSURF"} or not m.show_viewport or not m.show_render:
            raise ValueError(m.name)
        if m.type=="SUBSURF" and m.levels!=m.render_levels:
            raise ValueError("Inconsistent preview levels")
if "hidden by garment" not in body.data.materials[9].name: raise ValueError("Torso mask mismatch")
if mode=="evaluated":
    bpy.context.window.scene=s
    dg=bpy.context.evaluated_depsgraph_get()
    objs=[o.evaluated_get(dg) for o in objs]
def surface(o,is_body):
    mesh=o.data
    if mode=="cage":
        verts=mesh.vertices
        if is_body:
            keys=mesh.shape_keys.key_blocks
            if len(keys)!=2 or keys[1].value!=1: raise ValueError("Identity key mismatch")
            verts=keys[1].data
        elif mesh.shape_keys: raise ValueError("Unexpected cloth shape")
        matrix=o.matrix_basis
    else:
        verts=mesh.vertices
        matrix=o.matrix_world
    points=[matrix @ v.co for v in verts]
    mesh.calc_loop_triangles()
    tris=[(tuple(t.vertices), t.polygon_index) for t in mesh.loop_triangles
          if not is_body or mesh.polygons[t.polygon_index].material_index!=9]
    return BVHTree.FromPolygons(points,[t[0] for t in tris],all_triangles=True),tris,points
tree,bt,bp=surface(objs[0],True)
result=dict(mode=mode,sha256=digest,body_triangles=len(bt),garments={})
for garment in objs[1:]:
    cloth,gt,gp=surface(garment,False)
    pairs=tree.overlap(cloth)
    faces=sorted({gt[j][1] for i,j in pairs})
    bf=sorted({bt[i][1] for i,j in pairs})
    result['garments'][garment.name]=dict(triangle_pairs=len(pairs),
        garment_polygons=len(garment.data.polygons),garment_indices=faces,body_indices=bf)
    print("CHECK",mode,garment.name,len(pairs),len(faces),len(bf),flush=True)
result.update(seconds=time.monotonic()-start,peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
with Path(dest).open("x") as fp: json.dump(result,fp,indent=1)
