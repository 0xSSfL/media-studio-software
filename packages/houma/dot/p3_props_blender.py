# Imported 2026-12-25 from Free Delivery canonical snapshot (619-entry final-source.zip,
# sha256 459beed5...), path/config adaptations only; see docs/FREE-DELIVERY-INTEGRATION.md.
"""blender -b -t 1 --python source/p3_props_blender.py
Writes an editable, packed, native asset catalogue from the very same meshes as
the animation. No external models, environment maps, images, downloads, or music.
Blender Python must include numpy (bundled in tested 3.4)."""
import bpy,sys,math,os
from pathlib import Path
import numpy as np
from mathutils import Vector
SRC=Path(__file__).resolve().parent;sys.path.insert(0,str(SRC))
from p3_props_geometry import objects
sys.path.insert(0,str(SRC))
import config as _config
ART=_config.art_dir()/'p3_props';ART.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); scene=bpy.context.scene;scene.name='Houma • Free Delivery | furniture asset table'
def rgb(c):
 s=np.array(c)/255.
 return tuple(np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4))+(1.,)
def vecgroup(n,label):
 c=bpy.data.collections.new(n);scene.collection.children.link(c);e=bpy.data.objects.new(label,None);c.objects.link(e);e.empty_display_type='PLAIN_AXES';e.empty_display_size=.08
 return c,e
matcache={}
def mat_for(col,typ):
 k=(tuple(col),typ)
 if k in matcache:return matcache[k]
 m=bpy.data.materials.new(['Primer','Hand dyed velvet','Cedar | lacquer','Kilim | geometric weave','Patinated metal'][typ]+' '+str(tuple(map(int,col))));m.diffuse_color=rgb(col);m.use_nodes=True;t=m.node_tree;bs=t.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=rgb(col)
 bs.inputs['Roughness'].default_value=.81 if typ in (1,3) else .42 if typ==2 else .33;bs.inputs['Metallic'].default_value=.59 if typ==4 else .04
 if typ in (1,3):
  sh=bs.inputs.get('Sheen Weight') or bs.inputs.get('Sheen')
  if sh is not None:sh.default_value=.27
 coord=t.nodes.new('ShaderNodeTexCoord');noise=t.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=480 if typ in (1,3) else 52;noise.inputs['Detail'].default_value=2.5;t.links.new(coord.outputs['Generated'],noise.inputs['Vector'])
 bump=t.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18 if typ in (1,3) else .12;bump.inputs['Distance'].default_value=.00016 if typ in (1,3) else .00035;t.links.new(noise.outputs['Fac'],bump.inputs['Height']);t.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
 if typ==3:
  img=bpy.data.images.get('Houma kilim • permanent woven repeat')
  if not img:
   w=512;Y,X=np.mgrid[0:w,0:w]/w;tri=lambda x:abs(x-np.floor(x+.5))*2;cy=np.floor(Y*2.7+.5);dens=tri(X*4.1+.5*cy)*.98+tri(Y*2.7);e=abs(dens-.80);ie=abs(dens-.48);r=tri(Y*2.7+.5)
   pix=np.ones((w,w,4),np.float32);pix[:,:,:3]=rgb(col)[:3]
   for mask,factors in [(e<.14,[.38,.3,.32]),((e<.045)|(ie<.075),[1.6,3.2,3.4]),(dens<.11,[.57,.91,1.97]),(r<.07,[.5,.5,.8]),(r<.027,[1.91,4.6,4.0])]:pix[mask,:3]*=factors
   img=bpy.data.images.new('Houma kilim • permanent woven repeat',w,w);img.pixels.foreach_set(np.clip(pix,0,1).ravel().tolist());img.pack()
  T=t.nodes.new('ShaderNodeTexImage');T.image=img;t.links.new(coord.outputs['UV'],T.inputs['Vector']);t.links.new(T.outputs['Color'],bs.inputs['Base Color'])
 matcache[k]=m;return m
def group(kind,offset):
 c,e=vecgroup(kind.upper()+' • editable geometry',kind.title()+' • root / front footprint center');e.location=offset
 for name,v,n,uv,faces,col,typ in objects(kind,True,True):
  mesh=bpy.data.meshes.new(name);mesh.from_pydata(v.tolist(),[],faces.tolist());mesh.update();o=bpy.data.objects.new(name,mesh);c.objects.link(o);o.parent=e;mesh.materials.append(mat_for(col,typ))
  for f in mesh.polygons:f.use_smooth=True
  try:
   mesh.use_auto_smooth=True;mesh.normals_split_custom_set_from_vertices([tuple(x) for x in n])
  except (AttributeError,RuntimeError):pass
  if typ==3:
   tex=mesh.uv_layers.new(name='Kilim Authored UV')
   ids=np.array([lp.vertex_index for lp in mesh.loops]);tex.data.foreach_set('uv',uv[ids][:,[0,2]].astype('float32').ravel())
 return c,e
sofa,root=group('sofa',(0,0,0));cart,_=group('dolly',(1.40,.12,0));pillow,_=group('cushion',(-1.18,.1,0))
# Dolly and cushion remain fully editable, independently positioned as an asset collection.
cart.hide_render=True;pillow.hide_render=True
for n,coord in {'Grip L':(-.446,-.060,.095),'Grip R':(.446,-.060,.095),'Seat hip':(0,.112,.2345),'Front left foot':(-.437,-.007,0),'Front right foot':(.437,-.007,0)}.items():
 e=bpy.data.objects.new(n,None);sofa.objects.link(e);e.parent=root;e.location=coord;e.empty_display_size=.015;e.empty_display_type='SPHERE';e.hide_render=True
def orient(o,aim):o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler()
world=bpy.data.worlds.new('Warm hazy shade');world.use_nodes=True;scene.world=world;world.node_tree.nodes.get('Background').inputs[0].default_value=(.63,.68,.78,1);world.node_tree.nodes.get('Background').inputs[1].default_value=.44
for i,(pos,power,size,color) in enumerate([((-1.7,-2.2,2.9),205,3.5,(1,.83,.63)),((1.0,-.9,1.8),54,2.3,(.73,.90,1)),((1.2,2.4,2.5),175,2.1,(1,.81,.57))]):
 ld=bpy.data.lights.new('Softbox '+str(i),'AREA');ld.energy=power;ld.shape='DISK';ld.size=size;ld.color=color;o=bpy.data.objects.new(ld.name,ld);scene.collection.objects.link(o);o.location=pos;orient(o,(0,.12,.2))
cd=bpy.data.cameras.new('Hero furniture • film camera');cam=bpy.data.objects.new(cd.name,cd);scene.collection.objects.link(cam);cam.location=(.87,-3.5,1.25);orient(cam,(0,.13,.235));scene.camera=cam;cd.type='ORTHO';cd.ortho_scale=1.23
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True;scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.film_transparent=True
scene['asset_notes']='X right, +Y back, +Z up. All meshes in sofa-width units. Insertion point = front feet-line centre. Alt-H and enable collections to view separate dolly and cushion. No external dependencies. Local raster matches these triangle meshes.'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ART/'Free-Delivery-furniture.blend'),compress=True)
