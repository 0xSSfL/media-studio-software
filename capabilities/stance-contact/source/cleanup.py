"""Opt-in native foot contact correction on exact CMU 104_02 pose action.
No change to original scene, rig or action; new editable duplicate action.
All geometry measurements use stable evaluated shoe component vertex IDs.
"""
import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Vector,Matrix,Quaternion
import numpy as np
P=Path(__file__).resolve().parents[1];S=P.parent/'studio-motion-library/Amin-CMU-104-02-TECHNICAL-HOLD.blend'
src_hash=hashlib.sha256(S.read_bytes()).hexdigest()
scene=bpy.context.scene;rig=next(o for o in scene.objects if o.type=='ARMATURE');shoe=next(o for o in scene.objects if o.type=='MESH' and 'shoe volume fitting' in o.name)
source=rig.animation_data.action;action=source.copy();action.name='CMU_104_02_CONTACT_CORRECTION_60_107_OPTIN';rig.animation_data.action=action
j=json.loads((P/'evidence/SOURCE-SHOE-TRACK.json').read_text());neutral=np.array(j['neutral']);groups={('L' if neutral[g,0].mean()>0 else 'R'):np.array(g) for g in j['groups']}
patch={}
for side,g in groups.items():
    low=g[neutral[g,2]<=np.percentile(neutral[g,2],12)]
    heel=low[neutral[low,1]>=np.percentile(neutral[low,1],70)]
    front=low[neutral[low,1]<=np.percentile(neutral[low,1],35)]
    patch[side]=(heel,front)
data={k['frame']:np.array(k['coords']) for k in j['frames']}
def anchors(a,s):
    return [a[k].mean(0) for k in patch[s]]
def smooth(x):x=max(0,min(1,float(x)));return x*x*(3-2*x)
segments=[('R',58,74),('L',73,89),('R',88,104),('L',103,119)]
footprints=[]
for side,start,end in segments:
    fs=list(range(max(60,start),min(107,start+2)+1));heel=np.mean([anchors(data[f],side)[0][:2] for f in fs],axis=0)
    mid=max(60,min(107,start+7));h,t=anchors(data[mid],side);d=t[:2]-h[:2];d/=np.linalg.norm(d)
    L=float(np.linalg.norm(neutral[patch[side][1]].mean(0)[:2]-neutral[patch[side][0]].mean(0)[:2]))
    toe=heel+d*L
    footprints.append({'side':side,'start':start,'end':end,'heel':heel.tolist(),'forefoot':toe.tolist(),'direction':d.tolist(),'length':L})
def desired(f,s):
    # Include 2-frame ease-in/out for swing trajectory; core stance is full.
    for q in footprints:
        if q['side']==s and q['start']-2<=f<=q['end']+2:
            p=f-q['start'];w=smooth((p+2)/2)*smooth((q['end']+2-f)/2)
            # Separate heel strike / flat / toe-off. Source roll was poorly
            # retargeted (both patches rose together), hence explicit phase.
            timing=np.array([0,2,4,8,11,14,16]);angles=np.array([20,10,0,0,-8,-24,-34])
            pitch=float(np.interp(p,timing,angles));u=smooth((p-5)/7)
            target=np.array(q['heel'])*(1-u)+np.array(q['forefoot'])*u
            return w,pitch,u,target,q
    return 0.,0.,0.,None,None
def evaluate():
    bpy.context.view_layer.update();o=shoe.evaluated_get(bpy.context.evaluated_depsgraph_get());m=o.to_mesh()
    a=np.array([tuple(o.matrix_world @ v.co) for v in m.vertices]);o.to_mesh_clear()
    assert len(a)==len(neutral);return a
def bone(name):return rig.pose.bones[name]
def head(name):return bone(name).head.copy()
def refresh():bpy.context.view_layer.update()
def rotate_about(name,q):
    b=bone(name);loc=b.location.copy();scale=b.scale.copy();h=b.head.copy()
    m=Matrix.Translation(h)@q.to_matrix().to_4x4()@Matrix.Translation(-h)@b.matrix
    b.matrix=m;b.location=loc;b.scale=scale;refresh()
def set_orientation(name,q):
    b=bone(name);loc=b.location.copy();scale=b.scale.copy()
    m=q.to_matrix().to_4x4();m.translation=b.head.copy();b.matrix=m;b.location=loc;b.scale=scale;refresh()
def solve_leg(side,target,q):
    u='upperleg01.'+side;k='lowerleg01.'+side;a='foot.'+side
    H=head(u);K=head(k);A=head(a);l1=(K-H).length;l2=(A-K).length
    v=target-H;distance=v.length;d=max(abs(l1-l2)+.0001,min(l1+l2-.001,distance))
    clamp=abs(d-distance)
    v.normalize();target=H+v*d
    along=(l1*l1-l2*l2+d*d)/(2*d);h=math.sqrt(max(0,l1*l1-along*along))
    pole=K-H-v*((K-H).dot(v))
    if pole.length<1e-6:pole=Vector((0,-1,0))-v*Vector((0,-1,0)).dot(v)
    pole.normalize();newK=H+v*along+pole*h
    rotate_about(u,(K-H).rotation_difference(newK-H))
    K2=head(k);A2=head(a)
    rotate_about(k,(A2-K2).rotation_difference(target-K2))
    set_orientation(a,q)
    return clamp,(head(a)-target).length
# Preserve each source pose matrix basis and root/arm curves before editing.
snap={};raw={}
for f in range(60,108):
 scene.frame_set(f);snap[f]={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
 raw[f]={b.name:b.matrix.copy() for b in rig.pose.bones}
# Source support Z errors, low-pass to avoid rigid framewise pelvis jump.
z=[]
for f in range(60,108):
 active=[s for s in 'LR' if desired(f,s)[0]>.95]
 m=min(data[f][groups[s],2].min() for s in active) if active else min(data[f][:,2])
 z.append(float(np.clip(-.68*m,-.055,.008)))
z=np.convolve(np.pad(z,(2,2),mode='edge'),np.array([1,2,3,2,1])/9,mode='valid')
records=[];positions=[];maxclamp=0
for f,dz in zip(range(60,108),z):
 scene.frame_set(f)
 for n,m in snap[f].items():bone(n).matrix_basis=m
 refresh()
 # Preserve source exact horizontal root and relative local pose; bounded Z only.
 b=bone('root');b.matrix=Matrix.Translation((0,0,float(dz)))@b.matrix;refresh()
 before=data[f];source_ank={s:raw[f]['foot.'+s].translation.copy() for s in 'LR'}
 source_q={s:raw[f]['foot.'+s].to_quaternion() for s in 'LR'}
 orientation={}
 for s in 'LR':
    w,pitch,u,tgt,seg=desired(f,s);q=source_q[s]
    if w>0:
      h,t=anchors(before,s);v=t-h;axis=Vector((-v[1],v[0],0)).normalized();cur=math.degrees(math.atan2(v[2],np.linalg.norm(v[:2])))
      q=Quaternion(axis,math.radians((cur-pitch)*w))@q
    orientation[s]=q
    set_orientation('foot.'+s,q)
 # Correct actual evaluated sole after roll, in world contact coordinates.
 clamps=[]
 for iteration in range(3):
    a=evaluate()
    for s in 'LR':
      w,pitch,u,tgt,seg=desired(f,s);g=groups[s];minz=float(a[g,2].min())
      h,t=anchors(a,s);pivot=h*(1-u)+t*u
      source_clear=max(0.,float(before[g,2].min()))
      if w>0:
        oh,ot=anchors(before,s);op=oh*(1-u)+ot*u
        # Eased target once, never reapply weight on iterative passes.
        goal=op[:2]*(1-w)+tgt*w
        delta=np.array([goal[0]-pivot[0],goal[1]-pivot[1],source_clear*(1-w)-minz])
      else:
        # Preserve genuine original swing clearance lost if root lowers.
        delta=np.array([0.,0.,source_clear-minz])
      if np.linalg.norm(delta)<.0003:continue
      cl,err=solve_leg(s,head('foot.'+s)+Vector(delta.tolist()),orientation[s]);clamps.append((s,float(cl),float(err)))
 a=evaluate()
 rec={'frame':f,'root_dz':float(dz),'clamp_max':max([v[1] for v in clamps],default=0),'solver_residual_max':max([v[2] for v in clamps],default=0),'feet':{}}
 for s in 'LR':
    w,pitch,u,tgt,seg=desired(f,s);h,t=anchors(a,s);pivot=h*(1-u)+t*u;orig_h,orig_t=anchors(before,s);orig_pivot=orig_h*(1-u)+orig_t*u
    rec['feet'][s]={'support_weight':w,'phase':None if not seg else f-seg['start'],'pitch_target':pitch,'old_min_z':float(before[groups[s],2].min()),'new_min_z':float(a[groups[s],2].min()),'heel_xyz':h.tolist(),'forefoot_xyz':t.tolist(),'target_xy':None if tgt is None else tgt.tolist(),'old_pivot_error_xy':None if tgt is None else float(np.linalg.norm(orig_pivot[:2]-tgt)),'new_pivot_error_xy':None if tgt is None else float(np.linalg.norm(pivot[:2]-tgt))}
 # Key only root translation and the three modified limb rotations; no local
 # translation, bone scaling, arm/spine/head keys changes.
 bone('root').keyframe_insert('location',frame=f,group='root')
 for s in 'LR':
    for n in ('upperleg01.','lowerleg01.','foot.'):
        b=bone(n+s);assert b.rotation_mode=='QUATERNION';b.keyframe_insert('rotation_quaternion',frame=f,group=b.name)
 records.append(rec)
 print(f,round(float(dz),3),[(s,round(rec['feet'][s]['new_min_z'],3),rec['feet'][s]['new_pivot_error_xy']) for s in 'LR'], 'clamp',rec['clamp_max'],flush=True)
# exact source preserved as separate action, not just file; save only duplicate.
source.use_fake_user=True
action.use_fake_user=True
scene.frame_start=60;scene.frame_end=107;scene.frame_set(60)
scene['HoumaContactStudy']='Native source action retained; opt-in correction 60–107, diagnostic only.'
(P/'evidence/CONTACT-RESULT.json').write_text(json.dumps({'source_sha256':src_hash,'source_action':source.name,'new_action':action.name,'footprints':footprints,'patch_vertex_counts':{s:[len(x) for x in patch[s]] for s in 'LR'},'frames':records},indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(P/'output/Amin-CMU-104-02-CONTACT-CORRECTED-HOLD.blend'))
assert hashlib.sha256(S.read_bytes()).hexdigest()==src_hash
