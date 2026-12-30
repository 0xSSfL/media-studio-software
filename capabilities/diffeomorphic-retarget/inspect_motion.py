import bpy, pathlib, math
from mathutils import Vector
root=pathlib.Path(__file__).resolve().parent
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
# Diagnostic only, do not change saved action or source. Frame-specific tracking shows full body.
for o in list(scene.objects):
 if o.type in {'CAMERA','LIGHT'}: bpy.data.objects.remove(o,do_unlink=True)
 elif o.type=='MESH' and not any(m.type=='ARMATURE' for m in o.modifiers) and not o.parent: o.hide_render=True
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=False
scene.render.resolution_x=460;scene.render.resolution_y=580;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Inspection world');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.24,.24,.24,1)
bpy.ops.mesh.primitive_plane_add(size=12,location=(0,-1,-.008))
floor=bpy.context.object;mat=bpy.data.materials.new('floor');mat.diffuse_color=(.35,.36,.37,1);floor.data.materials.append(mat)
def aim(o,p):o.rotation_euler=(p-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=2.3;scene.camera=cam
for loc,pow,size in [((3,-3,4),700,4),((-3,-1,3),400,4)]:
 bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=pow;o.data.size=size;aim(o,Vector((0,-1,.9)))
for f in [1,24,48,72,96,120,144,168,198]:
 scene.frame_set(f)
 q=rig.matrix_world @ rig.pose.bones['root'].head;center=Vector((q.x,q.y,.9))
 cam.location=center+Vector((3,-4,.6));aim(cam,center)
 scene.render.filepath=str(root/f"frame-{f:03}.png");bpy.ops.render.render(write_still=True)
