import sys, pathlib, bpy, addon_utils, json, time
root=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(root))
module=addon_utils.enable('retarget_bvh',default_set=True)
assert module is not None
from retarget_bvh.bsettings import BD
from retarget_bvh.utils import setSilentMode, getErrorMessage
setSilentMode(True)
scene=bpy.context.scene;scene.render.fps=24
rig=next(o for o in scene.objects if o.type=='ARMATURE')
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
# Isolated copy; clear old pose/action only in duplicate loaded source, never save over it.
rig.animation_data_clear()
for bone in rig.pose.bones: bone.matrix_basis.identity()
BD.ensureInited(scene)
scene.McpSourceRig="CMU (MB)"
scene.McpTargetRig="Houma MPFB 163 deform rig"
print("OPERATOR PROPS",[(p.identifier,p.type) for p in bpy.ops.mcp.load_and_retarget.get_rna_type().properties],flush=True)
t=time.monotonic()
result=bpy.ops.mcp.load_and_retarget(filepath=str(root/'104_02.bvh'),useAutoTarget=False,useAutoSource=False,useAllFrames=False,startFrame=1,endFrame=177,useAutoScale=True,useDefaultSS=False,ssFactor=5)
print("OPERATOR",result,getErrorMessage(),flush=True)
assert rig.animation_data and rig.animation_data.action
act=rig.animation_data.action
print("ACTION",act.name,tuple(act.frame_range),len(act.fcurves),flush=True)
scene.frame_start=round(act.frame_range[0]);scene.frame_end=round(act.frame_range[1])
frames=[]
for f in range(scene.frame_start,scene.frame_end+1):
 scene.frame_set(f)
 coords={n:list(rig.matrix_world @ rig.pose.bones[n].head) for n in ['root','head','foot.L','foot.R','toe1-1.L','toe1-1.R','wrist.L','wrist.R']}
 frames.append({'f':f,'coords':coords})
print("ROOT EXCURSION",[max(x["coords"]["root"][i] for x in frames)-min(x["coords"]["root"][i] for x in frames) for i in range(3)],flush=True)
act.name='CMU_104_02_NeutralWalk_Houma_native_test'
(root/'motion-neutral.json').write_text(json.dumps({'frames':frames,'source':'CMU 104_02 120Hz skip calibration','action':act.name,'time_s':time.monotonic()-t},indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Amin-CMU-104-02-TECHNICAL-HOLD.blend'))
