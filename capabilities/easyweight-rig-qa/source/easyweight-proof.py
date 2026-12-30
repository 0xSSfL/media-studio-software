import bpy, addon_utils, os, json, math, hashlib, sys
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'
SRC=ROOT.parent/'astra-grip-study/grip-HOLD.blend'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
original_hash=digest(SRC)
assert bpy.app.version[:3]==(4,3,2)
assert not bpy.app.online_access
# Imported official exact extension contents as legacy module in local temp profile.
addon_utils.enable('easyweight',default_set=True,persistent=False)
import easyweight
from easyweight import rogue_weights as rw
assert Path(easyweight.__file__).is_relative_to(ROOT/'profile')
assert Path(bpy.utils.user_resource("CONFIG")).is_relative_to(ROOT/'profile')
scene=bpy.context.scene;mesh=bpy.data.objects['L | anatomical hand and wrist'];rig=bpy.data.objects['MPFB data-only reconstructed 163-bone rig']
# Mesh was loaded from original read-only source into Blender memory; save only output copies.
bpy.ops.object.select_all(action='DESELECT');mesh.select_set(True);bpy.context.view_layer.objects.active=mesh
assert mesh.mode=='OBJECT'
def scan():
    assert bpy.ops.object.calculate_weight_islands()=={'FINISHED'}
    return {g.name:{'sizes':sorted(i.num_verts for i in g.islands),'expected':g.num_expected_islands} for g in mesh.island_groups}
def weights(i):
    return {g.group:float(g.weight) for g in mesh.data.vertices[i].groups}
def restore_weights(i,original):
    for group in list(mesh.data.vertices[i].groups):
        mesh.vertex_groups[group.group].remove([i])
    for g,v in original.items():mesh.vertex_groups[g].add([i],v,'REPLACE')
def weight_digest():
    v=[sorted(weights(i).items()) for i in range(len(mesh.data.vertices))]
    return hashlib.sha256(json.dumps(v,separators=(',',':')).encode()).hexdigest()
base_hash=weight_digest();baseline=scan()
adj=rw.build_vert_connection_map(mesh.data);members=rw.build_vgroup_membership_map(mesh.data)
# Find a genuine single-island finger deform group, choose a distant already
# weighted vertex not in its group and not adjacent to it. Keep weight sum.
choices=[]
for name,d in baseline.items():
    if len(d['sizes'])!=1 or d['sizes'][0]<15:continue
    if not any(k in name.lower() for k in ('finger','index','thumb','middle','ring','pinky','little')):continue
    vg=mesh.vertex_groups[name];m=members[vg.index]
    mean=sum((mesh.data.vertices[i].co for i in m),mesh.data.vertices[0].co*0)/len(m)
    for v in mesh.data.vertices:
        if v.index in m or set(adj.get(v.index,[]))&m or not v.groups:continue
        sw=sum(g.weight for g in v.groups)
        if not .999<=sw<=1.001:continue
        choices.append(((v.co-mean).length,name,v.index))
assert choices,'no eligible genuine finger group'
distance,name,i=max(choices)
target=mesh.vertex_groups[name];initial=weights(i)
# Evaluate original actual frame f24 without Subsurf so vertex indices match.
scene.frame_set(24)
sub=[m for m in mesh.modifiers if m.type=='SUBSURF'];old_vis=[m.show_viewport for m in sub]
for m in sub:m.show_viewport=False
def eval_coords():
    bpy.context.view_layer.update();ob=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());tmp=ob.to_mesh()
    coords=[tuple(ob.matrix_world @ v.co) for v in tmp.vertices];ob.to_mesh_clear();assert len(coords)==len(mesh.data.vertices)
    return coords
base=eval_coords()
# 25% spurious finger influence on remote vertex. All preexisting influences
# are proportionally scaled; no unnormalized-weight confound.
for j,w in initial.items():mesh.vertex_groups[j].add([i],w*.75,'REPLACE')
target.add([i],sum(initial.values())*.25,'REPLACE');bpy.context.view_layer.update()
fault=scan();assert len(fault[name]['sizes'])==2 and fault[name]['sizes'][0]==1
fault_co=eval_coords()
# Actual addon operator selects the exact rogue vertex; no UI/viewport needed.
assert bpy.ops.object.focus_smallest_weight_island(vgroup=name,enter_wp=False,focus_view=False)=={'FINISHED'}
selected=[v.index for v in mesh.data.vertices if v.select];assert selected==[i],selected
# Save evidence copy with actual rogue location selected; source unchanged.
for m,v in zip(sub,old_vis):m.show_viewport=v
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'HAND-ROGUE-DETECTED.blend'))
# Restore exact original memberships, not broad destructive normalization.
restore_weights(i,initial);bpy.context.view_layer.update();fixed=scan();assert fixed==baseline
assert weight_digest()==base_hash
for m in sub:m.show_viewport=False
fixed_co=eval_coords()
for m,v in zip(sub,old_vis):m.show_viewport=v
err=math.dist(base[i],fault_co[i]);restored_err=max(math.dist(a,b) for a,b in zip(base,fixed_co))
assert err>1e-5,err;assert restored_err<1e-8,restored_err
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'HAND-RESTORED-EXACT.blend'))
assert digest(SRC)==original_hash
report={'blender_version':bpy.app.version_string,'online_access':bpy.app.online_access,'addon_path':str(Path(easyweight.__file__).relative_to(ROOT)),'config_path':str(Path(bpy.utils.user_resource("CONFIG")).relative_to(ROOT)),'source_sha256':original_hash,'original_unchanged':True,'mesh_name':mesh.name,'vertices':len(mesh.data.vertices),'vertex_groups':len(mesh.vertex_groups),'rig_bones':len(rig.data.bones),'groups_scanned':len(baseline),'baseline_multicomponent':{k:d for k,d in baseline.items() if len(d['sizes'])>1},'target_group':name,'vertex':i,'rest_distance_from_group_centroid_m':distance,'baseline_islands':baseline[name],'injected_islands':fault[name],'selected_by_addon':selected,'restored_islands':fixed[name],'exact_weight_digest_before_after':base_hash,'frame':24,'fault_vertex_world_displacement_m':err,'restore_all_vertices_max_displacement_m':restored_err,'initial_weights':initial,'note':'Controlled fault, not an observed production fault. Baseline multi-island counts require artistic/technical investigation, not automatic deletion.'}
(ROOT/'evidence'/'RESULT.json').write_text(json.dumps(report,indent=2));print('RESULT',json.dumps(report),flush=True)
# Store neutral exact source topology and actual posed coordinates for evidence visualization.
(ROOT/'evidence'/'GEOMETRY.json').write_text(json.dumps({'edges':[tuple(e.vertices) for e in mesh.data.edges],'base':base,'fault':fault_co,'restored':fixed_co,'target_vertex':i,'group_vertices':sorted(members[target.index])}))
addon_utils.disable('easyweight',default_set=True)
print('PROOF COMPLETE')
