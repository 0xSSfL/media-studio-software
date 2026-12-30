from pathlib import Path
import bpy, time, json, math
from mathutils import Vector
P=Path(__file__).resolve().parents[1];O=P/'output'
scene=bpy.context.scene
scene.render.resolution_percentage=50
scene.cycles.samples=48
scene.cycles.use_denoising=False
scene.render.threads_mode='FIXED';scene.render.threads=4
scene.render.image_settings.file_format='PNG'
def render(name):
 scene.render.filepath=str(O/name);t=time.monotonic();bpy.ops.render.render(write_still=True);return time.monotonic()-t
# existing environment exactly, same render parameters for both.
a=render('TERRACE-A-ORIGINAL.png')
imgs={}
for k,path in [('diff','diff.jpg'),('normal','nor_gl.jpg'),('rough','rough.jpg')]:
 i=bpy.data.images.load(str(P/'input'/path),check_existing=True);i.colorspace_settings.name='sRGB' if k=='diff' else 'Non-Color';i.pack();imgs[k]=i
def uv_world(obj):
 uv=obj.data.uv_layers.new(name='PBR_metre_12x3'); obj.data.uv_layers.active=uv
 for poly in obj.data.polygons:
  n=poly.normal;axis=max(range(3),key=lambda i:abs(n[i]))
  for li in poly.loop_indices:
   co=obj.matrix_world @ obj.data.vertices[obj.data.loops[li].vertex_index].co
   if axis==1: u=co.x*(-1 if n.y>0 else 1);v=co.z
   elif axis==0: u=co.y*(1 if n.x>0 else -1);v=co.z
   else: u=co.x*(1 if n.z>0 else -1);v=co.y
   uv.data[li].uv=(u/12.0,v/3.0)
def material(obj):
 old=obj.data.materials[0];m=old.copy();m.name='Houma PBR • '+obj.name
 m.asset_mark();m.asset_data.description='Original palette with CC0 scanned wall microtexture; uses PBR_metre_12x3 UV (12×3m tile).'
 m['source']='https://polyhaven.com/a/beige_wall_002';m['license']='CC0';m['tile_width_m']=12.;m['tile_height_m']=3.
 nt=m.node_tree;N=nt.nodes;L=nt.links
 bsdf=next(n for n in N if n.type=='BSDF_PRINCIPLED');bump=next(n for n in N if n.type=='BUMP')
 old_col=bsdf.inputs['Base Color'].links[0].from_socket
 uv=N.new('ShaderNodeUVMap');uv.uv_map='PBR_metre_12x3';uv.label='UV at physical tile size';uv.location=(-980,-580)
 tex={}
 for idx,k in enumerate(('diff','rough','normal')):
  n=N.new('ShaderNodeTexImage');n.image=imgs[k];n.label={'diff':'CC0 diffuse / sRGB','rough':'CC0 roughness / Non-Color','normal':'CC0 OpenGL normal / Non-Color'}[k];n.location=(-770,-580-265*idx);n.extension='REPEAT';L.new(uv.outputs['UV'],n.inputs['Vector']);tex[k]=n
 # Keep former location palette, apply only measured fine luminance variation around 1.
 lum=N.new('ShaderNodeRGBToBW');lum.location=(-500,-570);L.new(tex['diff'].outputs['Color'],lum.inputs[0])
 remap=N.new('ShaderNodeMapRange');remap.location=(-320,-570);remap.inputs['From Min'].default_value=.10;remap.inputs['From Max'].default_value=.70;remap.inputs['To Min'].default_value=.76;remap.inputs['To Max'].default_value=1.13;L.new(lum.outputs[0],remap.inputs['Value'])
 mul=N.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1.;mul.location=(-65,5);mul.label='Preserve original hue, add scanned luminance'
 L.new(old_col,mul.inputs[1]);L.new(remap.outputs['Result'],mul.inputs[2]);L.new(mul.outputs[0],bsdf.inputs['Base Color'])
 L.new(tex['rough'].outputs['Color'],bsdf.inputs['Roughness'])
 nm=N.new('ShaderNodeNormalMap');nm.space='TANGENT';nm.uv_map='PBR_metre_12x3';nm.inputs['Strength'].default_value=.45;nm.location=(-320,-1110);L.new(tex['normal'].outputs['Color'],nm.inputs['Color'])
 # Existing macro/hand-made bump retained, screened scan adds smaller detail.
 L.new(nm.outputs['Normal'],bump.inputs['Normal'])
 obj.data.materials[0]=m
 return m
for name in ('Limewash · honey and cream','Limewash · coral'):
 o=bpy.data.objects[name];uv_world(o);material(o)
b=render('TERRACE-B-SCANNED-PBR.png')
# Native preset and A/B scene in same pack; append named marked materials, using source UV recipe.
bpy.ops.wm.save_as_mainfile(filepath=str(O/'HOUMA-PLASTER-PBR-ASSET.blend'))
(O/'render-receipt.json').write_text(json.dumps({'resolution':[960,540],'samples':48,'threads':4,'seconds_A':a,'seconds_B':b,'maps':{k:{'size':list(i.size),'colorspace':i.colorspace_settings.name,'packed':bool(i.packed_file)} for k,i in imgs.items()},'modified_objects':['Limewash · honey and cream','Limewash · coral'],'lighting_unchanged':True},indent=2))
