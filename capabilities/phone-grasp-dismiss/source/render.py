import bpy,sys,os,time
from pathlib import Path
sys.path.insert(0,'.')
from common import *
dst=Path(os.environ.get('DST','preview'));dst.mkdir(exist_ok=True)
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=int(os.environ.get('SAMP','2'))
s.render.threads_mode='FIXED';s.render.threads=7;s.render.use_persistent_data=True
s.cycles.use_denoising=False;s.cycles.max_bounces=1;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=0;s.cycles.use_adaptive_sampling=False
s.render.resolution_x=int(os.getenv('WIDTH','768'));s.render.resolution_y=s.render.resolution_x*9//16
s.render.resolution_percentage=int(os.environ.get('PCT','60'));s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=8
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
fr=os.environ.get('FR','220 245 267 290 311 329 352 359 371 383 388 407 424 443 452 474')
fl=range(*[int(v) for v in fr.split(':')]) if ':' in fr else list(map(int,fr.split()))
for i in fl:
 out=dst/f'{i:04d}.png'
 if out.exists():continue
 s.frame_set(i);s.render.filepath=str(out.absolute());start=time.monotonic();bpy.ops.render.render(write_still=True)
 print('FRAME',i,s.camera.name,round(time.monotonic()-start,2),flush=True)
