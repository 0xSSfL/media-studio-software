"""Same fixed camera, floor, lights and old existing Amin mesh for A/B.
Source action and opt-in action rendered in duplicated .blend only.
"""
import bpy,math,time,json
from mathutils import Vector
from pathlib import Path
P=Path(__file__).resolve().parents[1];s=bpy.context.scene;r=next(o for o in s.objects if o.type=='ARMATURE')
for o in list(s.objects):
    if o.type in ('CAMERA','LIGHT'): o.hide_render=True
    elif o.type=='MESH' and not any(m.type=='ARMATURE' for m in o.modifiers) and not o.parent:o.hide_render=True
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=8;s.cycles.use_denoising=False
s.render.resolution_x=512;s.render.resolution_y=384;s.render.resolution_percentage=100;s.render.threads_mode='FIXED';s.render.threads=6
s.render.image_settings.file_format='PNG'
s.world=bpy.data.worlds.new('Contact diagnostic sky');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.24,.24,.24,1)
def aim(o,p):o.rotation_euler=(p-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=12,location=(2.5,0,0));floor=bpy.context.object
mat=bpy.data.materials.new('Ground diagnostic 0.25m checker');mat.use_nodes=True;n=mat.node_tree.nodes;link=mat.node_tree.links
tex=n.new('ShaderNodeTexChecker');tex.inputs['Color1'].default_value=(.27,.29,.30,1);tex.inputs['Color2'].default_value=(.36,.38,.39,1);tex.inputs['Scale'].default_value=4
geo=n.new('ShaderNodeNewGeometry');link.new(geo.outputs['Position'],tex.inputs['Vector']);link.new(tex.outputs['Color'],n.get('Principled BSDF').inputs['Base Color']);n.get('Principled BSDF').inputs['Roughness'].default_value=.8;floor.data.materials.append(mat)
# Immutable physical floor reference: short black/amber marks outside the
# walking track, repeated every .25m. No camera tracking to disguise slip.
marker=bpy.data.materials.new('Reference marks');marker.diffuse_color=(.12,.10,.05,1)
for i in range(11):
    x=1.5+.25*i
    for y in (-.31,.48):
        bpy.ops.mesh.primitive_plane_add(size=1,location=(x,y,.0002));o=bpy.context.object;o.scale=(.011,.07,1);o.data.materials.append(marker)
bpy.ops.object.camera_add();cam=bpy.context.object;cam.name='FIXED contact camera';cam.data.type='ORTHO';cam.data.ortho_scale=3.6
center=Vector((2.7,.1,.76));cam.location=center+Vector((.55,-5,.9));aim(cam,center);s.camera=cam
for loc,pow,size in [((1.5,-3,4),900,4),((4.1,2,3),450,3)]:
    bpy.ops.object.light_add(type='AREA',location=loc);o=bpy.context.object;o.data.energy=pow;o.data.size=size;aim(o,center)
acts={'old':bpy.data.actions['CMU_104_02_NeutralWalk_Houma_native_test'],'new':bpy.data.actions['CMU_104_02_CONTACT_CORRECTION_60_107_OPTIN']}
# Reuse a fixed scene; render both in lockstep for easier regression review.
start=time.monotonic()
for f in range(60,108):
    for tag,act in acts.items():
        r.animation_data.action=act;s.frame_set(f);bpy.context.view_layer.update()
        s.render.filepath=str(P/f'frames-{tag}'/f'{f:03}.png');bpy.ops.render.render(write_still=True)
    if f%12==0:print('AB frame',f,'elapsed',round(time.monotonic()-start,2),flush=True)
(P/'evidence'/'RENDER-RECEIPT.json').write_text(json.dumps({'fixed_camera':list(cam.location),'camera_rotation':list(cam.rotation_euler),'ortho_scale':cam.data.ortho_scale,'floor_z':0.,'grid_m':.25,'render_seconds':time.monotonic()-start,'frames_each':48,'resolution':[512,384],'samples':8},indent=2))
r.animation_data.action=acts['new'];s.frame_set(60)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'output/Amin-CMU-104-02-FIXED-FLOOR-AB-EDITABLE-HOLD.blend'))
