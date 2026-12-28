import sys,os
sys.path.insert(0,'.')
from pose import *
from pathlib import Path
D0=Path.cwd();F=range(220,476)
v0=[o for o in obs if o.hide_viewport];fast([])
act=r.animation_data.action;act.use_fake_user=True
motion={};anim=[];errors=[]
for t in range(240,361):
 fset(t);motion[t]={n:B[n].matrix_basis.copy() for n in names}
def body(t):
 o=Body(motion[max(240,min(t,360))])
 dz=arc(t,[(220,0,0,-.042),(239,0,0,-.042),(251,0,0,-.038),(260,0,0,-.007),(270,0,0,-.011),(285,0,0,-.007),(298,0,0,.005),(308,0,0,.014),(319,0,0,.001),(323,0,0,.0013),(330,0,0,.00055)])
 o.l['root']=o.l['root'].copy()
 o.l['root'].translation+=rest['root'].to_quaternion().inverted()@dz
 o.refresh()
 err=animate(o,t)
 return o,err
for t in F:
 o,e=body(t)
 errors.append((t,*e));anim.append(o.l)
 if t%40==0:print('BAKING',t,e,flush=True)
print('CLAMPS',[(t,round(a*1000,1),round(b*1000,1)) for t,a,b in errors if max(a,b)>.0001],flush=True)
r.animation_data.action=bpy.data.actions.new('Amin | wake sit pick up dismiss | temporary')
def curve(a,path,j,values,g):
 f=a.fcurves.new(path,index=j,action_group=g);f.keyframe_points.add(len(values))
 f.keyframe_points.foreach_set('co',np.column_stack((np.array(F),values)).astype(np.float32).ravel())
 for k in f.keyframe_points:k.interpolation='LINEAR'
 f.update()
def bake(obj,qn,ps,qs):
 p=np.array(ps);z=[]
 for q in qs:
  if z and q.dot(z[-1])<0:q.negate()
  z.append(q)
 obj.rotation_mode='QUATERNION';obj.location=ps[0];obj.rotation_quaternion=z[0]
 a=r.animation_data.action if qn else phone.animation_data.action
 for prop,vals in [('location',p),('rotation_quaternion',np.array(z))]:
  for j,row in enumerate(vals.T):
   if np.ptp(row)>1e-6 or (not qn or qn=='root'):curve(a,obj.path_from_id(prop),j,row,qn or 'phone')
for n in names:
 if any(max(abs(x-y) for x,y in zip(k[n].to_scale(),[1,1,1]))>.0001 for k in anim[::16]):print('SCALE',n)
 bake(B[n],n,[k[n].translation for k in anim],[k[n].to_quaternion() for k in anim])
phone.animation_data_clear()
phone.rotation_mode='QUATERNION';phone.location,phone.rotation_quaternion=prop(220)
fset(375);bpy.context.view_layer.update()
cw=phone.constraints.new('CHILD_OF');cw.name='Carry with left wrist after grip'
cw.target=r;cw.subtarget='wrist.L';cw.inverse_matrix=(r.matrix_world@B['wrist.L'].matrix).inverted()
for t,v in [(220,0),(374,0),(375,1),(475,1)]:
 cw.influence=v;cw.keyframe_insert('influence',frame=t)
for fc in phone.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='CONSTANT'
for t in [375,385,404,443,475]:
 fset(t);print('FOLLOW',t,fmt(phone.matrix_world.translation),fmt(prop(t)[0]),flush=True)
 assert (phone.matrix_world.translation-prop(t)[0]).length<.0001

for o in obs:o.hide_viewport=o in v0
label.animation_data_clear()
for i,hid in [(220,False),(442,False),(443,True),(475,True)]:
 label.hide_render=label.hide_viewport=hid
 for name in ['hide_render','hide_viewport']:label.keyframe_insert(name,frame=i)
for o in [skin]+[x for x in obs if 'anatomical lid margin' in x.name]:
 k=o.data.shape_keys.key_blocks['WAKE closed lids' if o==skin else 'WAKE lid closure']
 for t,v in [(219,1),(225,1),(233,.25),(236,.44),(240,.19),(370,.10),(386,.04),(402,.09),(406,.95),(410,.12),(430,.08),(447,.06),(455,.26),(470,.1)]:
  k.value=v;k.keyframe_insert('value',frame=t)
# The dock cradles only the bottom of the case, leaving its sides clear.
def solid(name,c,d,q,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=c)
 ob=bpy.context.object;ob.name=name;ob.rotation_mode='QUATERNION';ob.rotation_quaternion=q;ob.scale=d
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 ob.data.materials.append(mat);m=ob.modifiers.new('Rounded','BEVEL');m.width=.002;m.segments=3
 return ob
mat=bpy.data.materials.new('Stand charcoal');mat.diffuse_color=(.055,.064,.071,1)
p,q=prop(220)
solid('Dock | base',(p.x,p.y+.015,.515),(.118,.117,.015),R(Z,-8),mat)
solid('Dock | stem',(p.x,p.y+.006,.545),(.035,.027,.05),R(Z,-8),mat)
solid('Dock | lip',p+q@V((0,-.081,.007)),(.077,.007,.034),q,mat)
solid('Dock | back',p+q@V((0,-.070,-.002)),(.058,.018,.008),q,mat)
def color(name,rgb):
 m=bpy.data.materials.new(name);m.use_nodes=True
 tree=m.node_tree;em=tree.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(*rgb,1);tree.links.new(em.outputs[0],tree.nodes['Material Output'].inputs[0]);return m
def assign(o,m):o.data.materials.clear();o.data.materials.append(m)
assign(label,color('Visible text',(1,.96,.86)));label.data.size=.0105;label.location.y=.010;obs["ALARM_TIME_EDITABLE"].location.y=.037
assign(screen,color('Active alarm',(.08,.18,.33)));node=next(n for n in screen.active_material.node_tree.nodes if n.type=='EMISSION')
for i,shade in [(220,(.075,.155,.28)),(442,(.075,.155,.28)),(443,(.008,.015,.025))]:
 node.inputs[0].default_value=(*shade,1);node.inputs[0].keyframe_insert('default_value',frame=i)
bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=.012,depth=.000015)
status=bpy.context.object;status.name='Dismiss target | visible until index touch';status.parent=phone;status.location=(.0075,-.014,.01626)
assign(status,color('Dismiss',(.98,.12,.032)))
for f,hid in [(220,False),(442,False),(443,True)]:
 status.hide_render=status.hide_viewport=hid
 for n in ['hide_render','hide_viewport']:status.keyframe_insert(n,frame=f)
def camera(i,name,cam,target,lens):
 c=bpy.data.objects.new(name,bpy.data.cameras.new(name));s.collection.objects.link(c)
 c.location=cam;c.rotation_euler=(V(target)-V(cam)).to_track_quat('-Z','Y').to_euler();c.data.lens=lens;c.data.clip_start=.012
 s.timeline_markers.new(name,frame=i).camera=c
 return c
s.timeline_markers.clear()
s.camera=camera(220,'Stir',(.25,.67,1.40),(-.65,1.025,.74),48)
camera(249,'Balance',(1.35,-1.18,1.42),(-.54,.50,.709),25.8)
camera(336,'Find the phone',(.985,.02,1.27),(-.29,.65,1.019),27)
camera(359,'Grip',(.02,.36,.936),(-.113,.918,.690),40)
camera(383,'Read',(.978,-.014,1.30),(-.267,.527,1.06),28)
camera(423,'Dismiss',(-.246,.458,1.184),(-.056,.393,1.008),34)
camera(455,'Release',(.96,-.01,1.32),(-.262,.436,1.096),30)
s.frame_start=220;s.frame_end=475;s.render.fps=24;s.frame_set(220)
s['scope']='Motion study only | separate V2-based take | no blanket or sound'
s.render.resolution_x=768;s.render.resolution_y=432;s.render.resolution_percentage=100
# Save the preview's matched light rig for offline review.
for o in obs:
 if o.type=='LIGHT':o.hide_render=True
# Soft directional study lights, preserving surface materials.
for i,(pos,power,size) in enumerate([((.48,1.38,2.38),68,.92),((.65,-.72,1.98),36,1.2)]):
 data=bpy.data.lights.new('Motion softbox','AREA');data.energy=power;data.shape='DISK';data.size=size
 light=bpy.data.objects.new('Motion softbox',data);s.collection.objects.link(light)
 light.location=pos;light.rotation_euler=(V((-.4,.50,.72))-V(pos)).to_track_quat('-Z','Y').to_euler()
s.view_settings.exposure=0
s.cycles.sample_clamp_indirect=1.1
s.render.use_simplify=True;s.render.simplify_subdivision_render=1

s.render.resolution_x=640;s.render.resolution_y=360;s.render.resolution_percentage=100
s.render.filepath="//render/"
bpy.ops.wm.save_as_mainfile(filepath=str(D0/os.environ.get('FILE','study.blend')),compress=True)
