import bpy,addon_utils,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
assert not bpy.app.online_access
addon_utils.enable('easyweight',default_set=True,persistent=False)
from easyweight import rogue_weights as rw
mesh=bpy.data.objects['L | anatomical hand and wrist']
bpy.ops.object.select_all(action='DESELECT');mesh.select_set(True);bpy.context.view_layer.objects.active=mesh
assert bpy.ops.object.calculate_weight_islands()=={'FINISHED'}
adj=rw.build_vert_connection_map(mesh.data);mem=rw.build_vgroup_membership_map(mesh.data)
result={}
for g in mesh.island_groups:
 if len(g.islands)<2:continue
 vg=mesh.vertex_groups[g.name];islands=rw.get_islands_of_vgroup(vg,adj,mem)
 big=max(islands,key=len);small=[a for a in islands if a!=big]
 result[g.name]=[{'vertex':i,'weight':vg.weight(i),'nearest_largest_island_vertex_distance_m':min((mesh.data.vertices[i].co-mesh.data.vertices[j].co).length for j in big),'other_weights':{mesh.vertex_groups[x.group].name:float(x.weight) for x in mesh.data.vertices[i].groups if x.group!=vg.index}} for a in small for i in a]
(ROOT/'evidence'/'BASELINE-SMALL-ISLANDS.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
addon_utils.disable('easyweight',default_set=True)
