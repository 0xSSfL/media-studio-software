"""Blender 4.3 Action profile. Shared deformation skeleton, independent fitted surfaces. No rig guessing."""
import bpy,math,hashlib,json
from pathlib import Path
from mathutils import Matrix
import numpy as np
from timeline import plan
RIG='Amin standard 163-bone editable fit'
SKIN='Amin visible uncovered skin fitting'
TOP='Amin fitted short sleeve polo outer shell'
PANTS='Amin fitted charcoal denim outer shell'
MARGINS=['WAKE '+side+' '+edge+' anatomical lid margin' for side in 'LR' for edge in ('upper','lower')]
EYES=[f'Fitted {part} {side}' for part in ('spatial iris','real eyeball') for side in 'lr']
EXTRAS=['WAKE capless full scalp shaped curl volume','WAKE capless scalp rooted fine curl locks','Art authored individually rooted swept eyebrow hairs','Art rooted close-shaven jaw and upper lip beard']
PARTS=[RIG,SKIN,TOP,PANTS]+MARGINS+EYES+EXTRAS
FACE={'lid':'WAKE closed lids','relaxed_mouth':'WAKE drowsy relaxed mouth','alert':'WAKE slight wake alert'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mat(m):return [list(r) for r in m]
def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False,use_scripts=False)
    return bpy.context.scene
def rest(r):
    return {b.name:[b.parent.name if b.parent else None,mat(b.matrix_local),b.length,b.inherit_scale,b.use_inherit_rotation,b.use_local_location,b.use_connect] for b in r.data.bones}
def validate_rig(r,spec):
    need(r.type=='ARMATURE','rig required')
    need(not r.constraints and not r.parent and not any(b.constraints for b in r.pose.bones),'bake constrained or parented control rig separately')
    ad=r.animation_data
    need(not ad or not(ad.drivers or ad.nla_tracks),'explicit bake required for drivers/NLA')
    cur=rest(r)
    need(set(cur)==set(spec),'bone names or count')
    for k,x in cur.items():
        y=spec[k]
        need(x[0]==y[0] and x[3:]==y[3:] and abs(x[2]-y[2])<1e-6 and np.max(np.abs(np.array(x[1])-y[1]))<1e-6,'rest mismatch '+k)
def frame(s,t):
    f=int(t);s.frame_set(f,subframe=t-f)
def motion_profile(s,r):
    frame(s,1)
    bones=rest(r); validate_rig(r,bones)
    need(s.render.fps==24 and s.render.fps_base==1 and (s.frame_start,s.frame_end)==(1,240),'clock')
    # Static unkeyed channels matter too. Bind exact basis channels without matrix decomposition.
    channels={}
    for b in r.pose.bones:
        mode=b.rotation_mode
        key={'QUATERNION':'rotation_quaternion','AXIS_ANGLE':'rotation_axis_angle'}.get(mode,'rotation_euler')
        channels[b.name]=[mode,list(b.location),key,list(getattr(b,key)),list(b.scale)]
    return dict(rest=bones,defaults=channels,matrix_world=mat(r.matrix_world),fps=24,range=[1,240],edit=plan(),units=s.unit_settings.scale_length)
def compatible_action(o,action):
    paths=set()
    for fc in action.fcurves:
        key=(fc.data_path,fc.array_index)
        need(key not in paths,'duplicate F-curve')
        paths.add(key)
        try:val=o.path_resolve(fc.data_path)
        except Exception as e:raise ValueError('missing channel '+fc.data_path) from e
        need(fc.array_index<(len(val) if hasattr(val,'__len__') else 1),'channel index')
    return len(paths)
def export(s,dst):
    r=s.objects[RIG];spec=motion_profile(s,r)
    actions={}
    for key,o in [('body',r)]+[(name,s.objects[name].data.shape_keys) for name in [SKIN]+MARGINS]:
        ad=o.animation_data
        need(ad and ad.action and not ad.drivers and not ad.nla_tracks,'need direct Action '+key)
        a=ad.action.copy();a.name='PERF.'+('body' if key=='body' else key)
        compatible_action(o,a)
        actions[key]=a
    spec['actions']={k:[a.name,len(a.fcurves)] for k,a in actions.items()}
    spec['face_controls']=FACE
    spec['target_roles']=PARTS
    spec['anchors']={'screen':'Phone visible screen','alarm':'ALARM_STATUS_EDITABLE','duvet':'MORNING_ACTOR_DUVET_EDITABLE','face':'CAM_WAKE_FACE_BEDSIDE','reach':'CAM_WAKE_REACH_OVERHEAD'}
    bpy.data.libraries.write(str((dst/'motion.blend').resolve()),set(actions.values()),fake_user=True,compress=True)
    (dst/'motion.json').write_text(json.dumps(spec,ensure_ascii=False))
    return spec
def skin_gate(o):
    a=o.data.color_attributes.get('Amin local skin tone')
    need(a is not None and a.domain=='POINT' and a.data_type=='FLOAT_COLOR' and len(a.data)==len(o.data.vertices),'skin color dependency')
    rgba=np.empty((len(a.data),4),dtype=np.float32);a.data.foreach_get('color',rgba.ravel())
    need(np.isfinite(rgba).all() and rgba[:,:3].mean()>0.001,'invalid skin color')
    return dict(n=len(a.data),name=a.name,domain=a.domain,type=a.data_type,sha256=hashlib.sha256(rgba.tobytes()).hexdigest())
def material_gate(o):
    if o.type!='MESH':return []
    d=o.data;seen=set();deps=[]
    def walk(tree):
        if not tree or tree.as_pointer() in seen:return
        seen.add(tree.as_pointer())
        for n in tree.nodes:
            if n.type=='GROUP':walk(n.node_tree)
            if n.type=='TEX_IMAGE':
                need(n.image and (n.image.packed_file or n.image.source=='GENERATED'),'unpacked/missing image '+o.name)
            if n.type=='UVMAP' and n.uv_map:need(n.uv_map in d.uv_layers,'missing UV '+n.uv_map)
            if n.type=='VERTEX_COLOR' or (n.type=='ATTRIBUTE' and n.attribute_type=='GEOMETRY'):
                k=n.layer_name if n.type=='VERTEX_COLOR' else n.attribute_name
                if k:
                    need(k in d.attributes,'missing geometry attribute '+k+' on '+o.name)
                    deps.append(k)
    for i in set(p.material_index for p in d.polygons):
        need(i<len(o.material_slots) and o.material_slots[i].material is not None,'material slot '+o.name)
        walk(o.material_slots[i].material.node_tree)
    return sorted(set(deps))
def bindings(actors):
    r=actors[RIG]
    for k in [SKIN,TOP,PANTS]:
        mods=[m for m in actors[k].modifiers if m.type=='ARMATURE' and m.object==r and m.show_render and m.show_viewport]
        need(len(mods)==1 and len(actors[k].vertex_groups)>0,'skin/cloth bind '+k)
    for k in MARGINS+EYES+EXTRAS:
        o=actors[k]
        need(o.parent==r and o.parent_type=='BONE' and o.parent_bone==('eye.'+k[-1].upper() if k in EYES else 'head'),'accessory '+k)
    return {k:material_gate(o) for k,o in actors.items() if o.type=='MESH'}
def apply(actors,src):
    spec=json.loads((src/'motion.json').read_text())
    r=actors[RIG];validate_rig(r,spec['rest']);deps=bindings(actors)
    tone=skin_gate(actors[SKIN])
    need(abs(bpy.context.scene.unit_settings.scale_length-spec['units'])<1e-8,'unit scale')
    with bpy.data.libraries.load(str((src/'motion.blend').resolve()),link=False) as (a,b):
        names=[v[0] for v in spec['actions'].values()]
        need(set(names)==set(a.actions),'clip data mismatch')
        b.actions=names
    routes=[]
    for k,act in zip(spec['actions'],b.actions):
        owner=r if k=='body' else actors[k].data.shape_keys
        need(owner and compatible_action(owner,act)==spec['actions'][k][1],'unbound '+k)
        ad=owner.animation_data
        need(not ad or not(ad.drivers or ad.nla_tracks),'face needs bake')
        routes.append((owner,act))
    for owner,act in routes:
        owner.animation_data_clear()
        owner.animation_data_create().action=act
    r.matrix_world=Matrix(spec['matrix_world'])
    for n,(mode,loc,key,rot,sc) in spec['defaults'].items():
        b=r.pose.bones[n];b.rotation_mode=mode;b.location=loc;setattr(b,key,rot);b.scale=sc
    bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
    return dict(tone=tone,materials=deps,actions=spec['actions'])
