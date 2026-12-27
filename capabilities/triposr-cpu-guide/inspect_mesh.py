import bpy, sys, math
from pathlib import Path
from mathutils import Vector
p=Path(sys.argv[sys.argv.index("--")+1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.ply_import(filepath=str(p/'mesh.ply'))
obj=bpy.context.selected_objects[0]
print("Mesh",len(obj.data.vertices),len(obj.data.polygons),"attrs",[(a.name,a.domain,a.data_type) for a in obj.data.color_attributes],flush=True)
# Vertex colors embedded in actual reconstructed mesh, never source planes.
attrs=obj.data.color_attributes
assert len(attrs)>0
material=bpy.data.materials.new('Native vertex color');material.use_nodes=True
nodes=material.node_tree.nodes;bsdf=nodes.get('Principled BSDF')
attr=nodes.new('ShaderNodeVertexColor');attr.layer_name=attrs[0].name
material.node_tree.links.new(attr.outputs['Color'],bsdf.inputs['Base Color']);bsdf.inputs['Roughness'].default_value=.8
obj.data.materials.clear();obj.data.materials.append(material)
for poly in obj.data.polygons: poly.use_smooth=True
pts=[obj.matrix_world@Vector(v) for v in obj.bound_box];mi=Vector([min(v[i] for v in pts) for i in range(3)]);ma=Vector([max(v[i] for v in pts) for i in range(3)]);center=(mi+ma)*.5;extent=max(ma-mi)
def aim(o,target):o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,loc,power,size):
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.name=name;o.data.energy=power;o.data.shape='DISK';o.data.size=size;aim(o,center)
area('Key',center+Vector((-2,-2,3))*extent,400*extent**2,extent*2)
area('Fill',center+Vector((-1,3,1))*extent,250*extent**2,extent*3)
area('Rim',center+Vector((2,1,3))*extent,300*extent**2,extent*2)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=24;scene.cycles.use_denoising=False
scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.20,.20,.20,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.6
scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=extent*1.25;scene.camera=cam
for az in [0,45,90,135,180,225,270,315]:
    rad=math.radians(az);cam.location=center+Vector((math.cos(rad)*3, math.sin(rad)*3,.06))*extent;aim(cam,center)
    scene.render.filepath=str(p/f'view-{az:03}.png');bpy.ops.render.render(write_still=True)
# Native mesh and material with a neutral default camera as editable source.
bpy.ops.wm.save_as_mainfile(filepath=str(p/'inspection.blend'))
