"""Ruelle des gouttes. Offline, parametric environment plates by Houma Phase 2.
Run: blender -b -t 4 -P exterior_world.py -- --scene street --format H
Requires Blender 4.3 or later. No external textures, network or add-ons.
World convention: Z up, +Y away from lens. Camera-safe story anchors are
written beside each plate. Courtyard and rooftop are separately modelled sets.
"""
import bpy, math, random, sys, argparse, os, json
from mathutils import Vector
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
P=argparse.ArgumentParser();P.add_argument('--scene',choices=['street','terrace'],default='street');P.add_argument('--format',choices=['H','V'],default='H');P.add_argument('--scale',type=int,default=100);P.add_argument('--samples',type=int,default=10);P.add_argument('--out',default=None);P.add_argument('--blend',action='store_true');P.add_argument('--blend-only',action='store_true',help='Write an editable self-contained set, without calculating a render');P.add_argument('--metadata-only',action='store_true');P.add_argument('--mint-crop',action='store_true',help='Production patch only: exact-camera rectangle around the herb and its ground shadow')
a=P.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
sys.path.insert(0,str(Path(__file__).resolve().parent))
import config as _config
OUT=Path(a.out) if a.out else _config.art_dir();OUT.mkdir(parents=True,exist_ok=True)
R=random.Random(7820 if a.scene=='street' else 267)
scene=bpy.context.scene
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene.render.engine='CYCLES';scene.cycles.samples=a.samples;scene.cycles.use_denoising=False
scene.cycles.max_bounces=4;scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=2;scene.cycles.sample_clamp_indirect=2;scene.cycles.sample_clamp_direct=8;scene.cycles.transparent_max_bounces=1
scene.render.resolution_x,scene.render.resolution_y=(1920,1080) if a.format=='H' else (1080,1920)
scene.render.resolution_percentage=a.scale;scene.render.threads_mode='FIXED';scene.render.threads=4
def lin(i):
 c=i/255;return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
def col(h):
 h=h.strip('#');return tuple(lin(int(h[i:i+2],16)) for i in (0,2,4))
def color(h):return (*col(h),1)
def shader(name,lo,hi=None,scale=3,bump=.18,rough=.69,metal=0,emit=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;b=n.get('Principled BSDF');b.inputs['Base Color'].default_value=color(lo);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
 if hi:
  pos=n.new('ShaderNodeNewGeometry');no=n.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=scale;no.inputs['Detail'].default_value=5.2;no.inputs['Roughness'].default_value=.76;l.new(pos.outputs['Position'],no.inputs['Vector'])
  cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.21;cr.color_ramp.elements[0].color=color(lo);cr.color_ramp.elements[1].position=.8;cr.color_ramp.elements[1].color=color(hi);l.new(no.outputs['Fac'],cr.inputs[0]);l.new(cr.outputs['Color'],b.inputs['Base Color'])
  if bump:
   tiny=n.new('ShaderNodeTexNoise');tiny.inputs['Scale'].default_value=45;tiny.inputs['Detail'].default_value=2;l.new(pos.outputs['Position'],tiny.inputs['Vector']);bu=n.new('ShaderNodeBump');bu.inputs['Strength'].default_value=bump;bu.inputs['Distance'].default_value=.023;l.new(tiny.outputs['Fac'],bu.inputs['Height']);l.new(bu.outputs[0],b.inputs['Normal'])
 if emit:b.inputs['Emission Color'].default_value=color(lo);b.inputs['Emission Strength'].default_value=emit
 return m
plaster=shader('Tadelakt · saffron and ochre','865239','dfa46a',1.5,.3)
sand=shader('Limewash · honey and cream','b58c67','eed1a1',2.1,.31)
coral=shader('Limewash · coral','985a46','e79d78',1.4,.32)
teal=shader('Weathered green joinery','154245','387a70',5,.25)
nav=shader('Blue painted shutters','263e4d','436b83',6,.24)
wood=shader('Old oiled cedar','533522','a27442',8,.29)
tile=shader('Glazed celadon','476b61','78a99a',3,.04,.31)
terra=shader('Unglazed terracotta','9e4930','cc8358',4,.22)
gold=shader('Chased bronze','77502a','d7a654',8,.12,.29,.62)
iron=shader('Wrought dark metal','242e34','3e4749',5,.18,.4,.32)
cream=shader('Cream canvas','b9a680','ead8ae',9,.29)
red=shader('Faded red canvas','9a4437','cb7260',9,.25)
lime=shader('Limestone','b5a181','dfd0ae',5,.2)
leafm=[shader('Leaves '+str(i),c,d,8,.09) for i,(c,d) in enumerate([('2d554d','527357'),('4a714f','7f995e'),('244041','597459'),('66835c','9bad6e')])]
flower=[shader('Flower'+str(i),c) for i,c in enumerate(['c14b52','db7064','9b3453','f2a578'])]
twigs=shader('Green stems','534837');black=shader('Recess dark','192d37')
glow=shader('Amber lit interior','f5a657',emit=1.8);lamp=shader('Lamp core cream','fff0b7',emit=5);glass=shader('Window dusk','426478','739391',2,0,.18,.18)
pave=shader('Wet blue basalt','475360','828d8a',1.6,.25,.25)
moder=shader('Dark mortar','37454f','727e7b',3,.21,.25)
roofmat=shader('Terrace cement','a48a77','d2baa0',2,.21,.48)
blue=shader('Distant cobalt','617782','93a0a1',1,.22)
# Mesh batching: world coordinates, grouped per material for low scene evaluation overhead.
batches={}; anchors={};cam=None
def face(verts,m):
 b=batches.setdefault(m.name,[[],[]]);p=len(b[0]);b[0].extend(verts);b[1].append(list(range(p,p+len(verts))))
def box(x,y,z,w,d,h,m):
 xx=x+w/2;X=x-w/2;Y=y-d/2;yy=y+d/2;Z=z;zz=z+h
 v=[(X,Y,Z),(xx,Y,Z),(xx,yy,Z),(X,yy,Z),(X,Y,zz),(xx,Y,zz),(xx,yy,zz),(X,yy,zz)]
 for f in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face([v[i] for i in f],m)
def lathe(x,y,z,profile,m,n=24):
 rings=[[(x+r*math.cos(i*2*math.pi/n),y+r*math.sin(i*2*math.pi/n),z+h) for i in range(n)] for h,r in profile]
 for u,v in zip(rings,rings[1:]):
  for i in range(n):face([u[i],u[(i+1)%n],v[(i+1)%n],v[i]],m)
 face(rings[0][::-1],m);face(rings[-1],m)
def cyl(A,B,r,m,n=6):
 u=Vector(A);v=Vector(B);axis=(v-u).normalized()
 if (v-u).length<.00001:return
 q=axis.cross(Vector((0,0,1)) if abs(axis.z)<.95 else Vector((1,0,0))).normalized()*r;t=axis.cross(q)
 v0=[u+q*math.cos(i*2*math.pi/n)+t*math.sin(i*2*math.pi/n) for i in range(n)];v1=[v+y-u for y in v0]
 for i in range(n):face([v0[i],v0[(i+1)%n],v1[(i+1)%n],v1[i]],m)
def path(points,r,m):
 for a,b in zip(points,points[1:]):cyl(a,b,r,m)
def cable(A,B,sag,r=.012,m=iron):
 u=Vector(A);v=Vector(B);path([u.lerp(v,i/18)-Vector((0,0,4*sag*(i/18)*(1-i/18))) for i in range(19)],r,m)
def point(name,p,energy,rgb,r=.25):
 d=bpy.data.lights.new(name,'POINT');d.energy=energy;d.color=rgb;d.shadow_soft_size=r;o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=p
def area(name,p,target,power,rgb,size):
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.color=rgb;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def camera(loc,tar,lens):
 global cam
 d=bpy.data.cameras.new('Painted plate camera');cam=bpy.data.objects.new('Painted plate camera',d);bpy.context.collection.objects.link(cam);cam.location=loc;cam.rotation_euler=(Vector(tar)-cam.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.sensor_fit='HORIZONTAL' if a.format=='H' else 'VERTICAL';scene.camera=cam;bpy.context.view_layer.update()
def ground(u,v,z):
 ring=cam.data.view_frame(scene=scene);xs=[q.x for q in ring];ys=[q.y for q in ring]
 dx=min(xs)+u*(max(xs)-min(xs));dy=min(ys)+(1-v)*(max(ys)-min(ys));D=cam.matrix_world.to_quaternion()@Vector((dx,dy,ring[0].z));return tuple(cam.location+D*((z-cam.location.z)/D.z))
def proj(v):
 r=world_to_camera_view(scene,cam,Vector(v));return [round(r.x,5),round(1-r.y,5)]
def win(x,y,z,w,h,m=nav,on=False,bal=False):
 # front facing window set with moulded reveals and offset shutters.
 box(x,y-.028,z,w+.15,.08,h+.15,sand);box(x,y-.087,z+.065,w+.01,.09,h+.02,wood)
 box(x,y-.144,z+.12,w-.13,.025,h-.15,glow if on else glass)
 for k in [-.23,.23]:box(x+k*w,y-.172,z+.11,.032,.045,h-.13,wood)
 for k in [.33,.67]:box(x,y-.173,z+k*h,w-.09,.043,.03,wood)
 for f in [-1,1]:
  X=x+f*w*.68;box(X,y-.15,z+.055,w*.29,.085,h,m)
  for k in range(9):box(X,y-.209,z+.12+k*(h-.16)/9,w*.28,.045,.02,m)
 box(x,y-.24,z-.02,w*1.64,.39,.10,lime)
 if bal:
  box(x,y-.44,z-.14,w*1.78,.82,.12,sand)
  for side in [-1,1]:path([(x+side*w*.84,y-.77,z+.56),(x+side*w*.84,y-.12,z+.56)],.026,iron)
  for t in range(13):
   X=x-w*.83+t*w*1.66/12; cyl((X,y-.77,z-.02),(X,y-.77,z+.56),.016,iron)
  for h0 in [.11,.55]:cyl((x-w*.87,y-.77,z+h0),(x+w*.87,y-.77,z+h0),.028,iron)
def grille(x,y,z,w,h,m=gold):
 for f in [-1,1]:
  for j in range(-6,8):
   # diagonal segments clipped within panel
   pts=[]
   for i in range(25):
    xx=-w/2+w*i/24;zz=f*xx*1.3+j*.17
    if -1e-3<=zz<=h:pts.append((x+xx,y,z+zz))
   if len(pts)>1:cyl(pts[0],pts[-1],.008,m,4)
def lantern(x,y,z,scale=1):
 s=scale;cyl((x,y+.04,z+.68*s),(x,y-.46*s,z+.68*s),.025*s,iron);cyl((x,y-.46*s,z+.68*s),(x,y-.46*s,z+.48*s),.014*s,iron)
 Y=y-.46*s;lathe(x,Y,z,[(0,.07*s),(.075*s,.2*s),(.35*s,.14*s),(.44*s,.05*s)],gold,6)
 lathe(x,Y,z+.07*s,[(0,.18*s),(.24*s,.13*s)],lamp,6)
 for j in range(6):
  an=j*math.pi/3;cyl((x+.18*s*math.cos(an),Y+.18*s*math.sin(an),z+.065*s),(x+.13*s*math.cos(an),Y+.13*s*math.sin(an),z+.33*s),.012*s,iron)
 point('Pool of amber light',(x,Y-.11*s,z+.18*s),120*s,(1,.48,.19),.17*s)
def pot(x,y,z,s=1,fol=True,bloom=False):
 lathe(x,y,z,[(0,.16*s),(.04*s,.19*s),(.35*s,.28*s),(.39*s,.33*s),(.45*s,.33*s),(.46*s,.27*s),(.415*s,.255*s)],terra)
 lathe(x,y,z+.423*s,[(0,.26*s),(.001,.26*s)],wood);lathe(x,y,z+.13*s,[(0,.221*s),(.035*s,.229*s)],sand)
 if fol:
  fan(x,y,z+.425*s,s,bloom)
def fan(x,y,z,s,bloom=False):
 for i in range(32):
  ang=R.random()*6.283;ss=R.uniform(.5,1.0)*s;D=(math.cos(ang),math.sin(ang));ht=R.uniform(.29,.85)*ss
  tip=(x+D[0]*ss*.26,y+D[1]*ss*.26,z+ht);cyl((x,y,z),tip,.006*s,twigs,4)
  for j in range(4):
   v=(j+1)/5;P0=Vector((x+(tip[0]-x)*v,y+(tip[1]-y)*v,z+ht*v))
   k=ang+(-1 if j%2 else 1)*.54;d=Vector((math.cos(k),math.sin(k),.48));side=Vector((-math.sin(k),math.cos(k),.18));L=ss*R.uniform(.15,.31)
   leafm0=R.choice(leafm);face([P0,P0+d*L*.40+side*L*.29,P0+d*L+Vector((0,0,-.035*s)),P0+d*L*.44-side*L*.25],leafm0)
  if bloom and i%2==0:
   for q in range(6):
    an=q*1.047;P0=Vector(tip);dv=Vector((math.cos(an),math.sin(an),.3));sv=Vector((-math.sin(an),math.cos(an),.2));L=.066*ss;face([P0,P0+dv*L*.6+sv*L*.43,P0+dv*L+Vector((0,0,.017*s)),P0+dv*L*.65-sv*L*.42],R.choice(flower))
mintm=[shader('Moroccan mint · '+str(i),lo,hi,13,.10,.50) for i,(lo,hi) in enumerate([('42773d','8dac46'),('49793b','9fb85c'),('284b39','709356'),('5b8541','b3be6a')])]
vein=shader('Mint midrib','8fa961');stemg=shader('Mint green stem','55804a')
def mint(x,y,z):
 # Identifiable mint: nodes in opposite/decussate pairs, pointed serrated
 # ovate leaf blades, recessed veins and fresh light-green tips. Leave the
 # forward third of the soil visible for Taher's pour.
 for j in range(20):
  an=R.random()*math.tau;rad=R.uniform(.045,.27)
  X=x+rad*math.cos(an);Y=y+.065+rad*.65*math.sin(an)
  H=R.uniform(.21,.51);A=Vector((X,Y,z));E=A+Vector((math.cos(an)*H*.40,math.sin(an)*H*.40,H))
  cyl(A,E,.0065,stemg,5)
  for k in range(4):
   t=.27+.22*k;B=A.lerp(E,t);angle=an+k*math.pi*.52
   for dr in [0,math.pi]:
    g=angle+dr+R.uniform(-.12,.12);D=Vector((math.cos(g),math.sin(g),R.uniform(.12,.53)));T=Vector((-math.sin(g),math.cos(g),.07));length=R.uniform(.117,.199)*(1-.6*k/4);width=length*.35;L=[];M=[];RR=[]
    for i in range(18):
     u=i/17;mid=B+D*length*u+Vector((0,0,length*.26*math.sin(math.pi*u)-length*.10*u*u))
     edge=width*(math.sin(math.pi*u)**.83)*(1-.32*u)*(.83 if i%2 else 1.03)
     L.append(mid+T*edge-Vector((0,0,edge*.2)));RR.append(mid-T*edge-Vector((0,0,edge*.14)));M.append(mid)
    mat=R.choice(mintm);mat2=R.choice([mat,mat,mintm[1],mintm[3]])
    for i in range(17):
     face([L[i],M[i],M[i+1],L[i+1]],mat);face([M[i],RR[i],RR[i+1],M[i+1]],mat2)
    path([M[1]+Vector((0,0,.001)),M[5]+Vector((0,0,.001)),M[11]+Vector((0,0,.001)),M[14]+Vector((0,0,.001))],.0018,vein)
def awning(x,y,z,width,depth):
 n=15;w=width/n
 for i in range(n):
  X=x-width/2+i*w;Y=y-depth;mat=cream if i%2 else red;frontZ=z-.48
  face([(X,y,z),(X+w,y,z),(X+w,Y,frontZ),(X,Y,frontZ)],mat)
  # scallop valance, repeat finial
  coords=[(X+w*i2/8,Y-.02,frontZ-.1-.11*math.sin(math.pi*i2/8)) for i2 in range(9)]
  face([(X,Y,frontZ),(X+w,Y,frontZ)]+coords[::-1],mat)
 for f in [-1,1]:
  X=x+f*width/2;cyl((X,y-.06,z-1.1),(X,y-depth,z-.48),.026,iron)
def arch(x,y,z,w,h,mat,trim):
 r=w/2;spring=h-r;edge=[(x-r,y,z),(x+r,y,z),(x+r,y,z+spring)]
 # soft horseshoe arch with cut stone keystones
 for i in range(1,30):
  an=i*math.pi/29;edge.append((x+r*math.cos(an),y,z+spring+r*math.sin(an)))
 face(edge,mat)
 for k in range(15):
  a0=k*math.pi/15+.018;a1=(k+1)*math.pi/15-.018
  face([(x+rr*math.cos(an),y-.02,z+spring+rr*math.sin(an)) for rr,an in [(r,a0),(r+.11,a0),(r+.11,a1),(r,a1)]],trim)
 for v in [-1,1]:box(x+v*(r+.054),y,z,.105,.12,spring,trim)
def stool(x,y,z=.06,s=.8):
 for dx in [-.19,.19]:
  for dy in [-.19,.19]:cyl((x+dx*s,y+dy*s,z),(x+dx*.80*s,y+dy*.80*s,z+.43*s),.035*s,wood)
 lathe(x,y,z+.41*s,[(0,.25*s),(.06*s,.25*s)],wood)
def cord(x0,x1,y,z):
 cable((x0,y,z+.05),(x1,y+.3,z+.4),.43,.016)
 for i in range(1,10):
  u=i/10;xx=x0+(x1-x0)*u;yy=y+.3*u;zz=z+.05+.35*u-4*.43*u*(1-u);lathe(xx,yy,zz-.23,[(0,.025),(.06,.059),(.11,.053),(.15,.025)],glow,8);cyl((xx,yy,zz-.1),(xx,yy,zz),.015,iron)
def far_city():
 for j in range(19):
  x=-18+j*2.15;y=R.uniform(18,27);h=R.uniform(2.5,5.0);w=R.uniform(2,3.4)
  box(x,y,-6,w,4,h+6,[blue,blue,nav,teal,sand,coral][j%6]);box(x,y,h-.05,w+.10,4.1,.14,sand if j%5==0 else blue)
  if j%3:
   cyl((x,y-1,h),(x,y-1,h+1.35),.016,iron);cyl((x-.6,y-1,h+1.25),(x+.6,y-1,h+1.25),.019,iron)
  for row0 in [-1.2,-3.1,-5]:
   for k in [-.5,.5]:
    box(x+k,y-2.03,h+row0,.36,.03,.58,glow if j%4==0 and row0==-1.2 else glass)
    box(x+k,y-2.05,h+row0-.04,.43,.06,.048,blue)
  if j%2:
   box(x+.46,y-1.1,h+.02,.61,.8,.52,blue);box(x+.46,y-1.1,h+.55,.68,.88,.07,nav)
   for k in [-1,1]:cyl((x-.6,y+k*.5,h+.05),(x-.6,y+k*.5,h+.98),.012,iron)

 # square tower with green ceramic top, distant and subdued
 X=-4.6;Y=26;box(X,Y,-5,1.54,1.54,14.4,blue);box(X,Y,9.25,1.65,1.65,.25,nav);box(X,Y,9.5,.85,.85,.88,blue);lathe(X,Y,10.36,[(0,.55),(.50,.01)],teal,4);cyl((X,Y,10.8),(X,Y,11.4),.028,gold)
def atmosphere():
 scene.world.use_nodes=True;sc=scene.world.node_tree;bg=sc.nodes.get('Background');bg.inputs[1].default_value=.42
 tex=sc.nodes.new('ShaderNodeTexCoord');sep=sc.nodes.new('ShaderNodeSeparateXYZ');sc.links.new(tex.outputs['Generated'],sep.inputs[0]);cr=sc.nodes.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=0;cr.color_ramp.elements[0].color=color('96a2bd');cr.color_ramp.elements[1].position=.65;cr.color_ramp.elements[1].color=color('344974');sc.links.new(sep.outputs['Z'],cr.inputs[0]);sc.links.new(cr.outputs[0],bg.inputs[0])
 # A broad dusk sweep seen only on camera; not added artificial warm ambient.
 geometry=sc.nodes.new('ShaderNodeNewGeometry');incoming=geometry.outputs['Incoming']
 sep2=sc.nodes.new('ShaderNodeSeparateXYZ');sc.links.new(incoming,sep2.inputs[0]);rang=sc.nodes.new('ShaderNodeMath');rang.operation='ABSOLUTE';sc.links.new(sep2.outputs['Z'],rang.inputs[0])
 gradient=sc.nodes.new('ShaderNodeValToRGB');rr=gradient.color_ramp;rr.elements[0].position=0;rr.elements[0].color=color('e6af9c');rr.elements[1].position=.83;rr.elements[1].color=color('283d65')
 for pos,C in [(.085,'ac919a'),(.23,'6f758c'),(.44,'4d6182')]:rr.elements.new(pos).color=color(C)
 sc.links.new(rang.outputs[0],gradient.inputs[0])
 vec=sc.nodes.new('ShaderNodeVectorMath');vec.operation='MULTIPLY';vec.inputs[1].default_value=(1.4,2.5,11);sc.links.new(incoming,vec.inputs[0])
 cl=sc.nodes.new('ShaderNodeTexNoise');cl.inputs['Scale'].default_value=5;cl.inputs['Detail'].default_value=4;sc.links.new(vec.outputs[0],cl.inputs[0]);cr2=sc.nodes.new('ShaderNodeValToRGB');cr2.color_ramp.elements[0].position=.31;cr2.color_ramp.elements[0].color=(.31,.36,.50,1);cr2.color_ramp.elements[1].position=.67;cr2.color_ramp.elements[1].color=(1,.99,.96,1);sc.links.new(cl.outputs['Fac'],cr2.inputs[0])
 mult=sc.nodes.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.inputs[0].default_value=.78;sc.links.new(gradient.outputs[0],mult.inputs[1]);sc.links.new(cr2.outputs[0],mult.inputs[2])
 vis=sc.nodes.new('ShaderNodeBackground');vis.inputs['Strength'].default_value=.80;sc.links.new(mult.outputs[0],vis.inputs[0]);lp=sc.nodes.new('ShaderNodeLightPath');mix=sc.nodes.new('ShaderNodeMixShader');sc.links.new(lp.outputs['Is Camera Ray'],mix.inputs[0]);sc.links.new(bg.outputs[0],mix.inputs[1]);sc.links.new(vis.outputs[0],mix.inputs[2]);sc.links.new(mix.outputs[0],sc.nodes.get('World Output').inputs[0])
 area('Apricot after-storm break',(-6,-4,11),(0,3,1),1220,(1,.62,.30),4.5)
 area('Blue from open sky',(2,0,12),(1,3,1),980,(.33,.57,1),9)
def shader_sky():
 # world gradient uses World Texture Coordinate Generated, backed by real world lights
 pass
def make_sign(x,y,z,w,h):
 path=OUT/'exterior_letterboard.png'
 if not path.exists():return
 mm=shader('Original hand-painted Arabic sign','d7bf78',rough=.48);ns=mm.node_tree.nodes;tx=ns.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(path));tx.image.pack();mm.node_tree.links.new(tx.outputs['Color'],ns.get('Principled BSDF').inputs['Base Color'])
 me=bpy.data.meshes.new('Fascia lettering');vs=[(x-w/2,y-.11,z),(x+w/2,y-.11,z),(x+w/2,y-.11,z+h),(x-w/2,y-.11,z+h)];me.from_pydata(vs,[],[(0,1,2,3)]);ob=bpy.data.objects.new('Original Arabic café sign',me);bpy.context.collection.objects.link(ob);me.materials.append(mm);uv=me.uv_layers.new(name='paint UV')
 for poly in me.polygons:
  for li,co in zip(poly.loop_indices,[(0,0),(1,0),(1,1),(0,1)]):uv.data[li].uv=co
 box(x,y-.045,z-.015,w+.055,.07,h+.03,wood)
def street():
 camera((-2.70,-7.35,1.65),(.60,6.4,3.0),27.5 if a.format=='H' else 18)
 if a.format=='V':camera((-1.5,-9.8,1.83),(1.04,6.2,3.65),27)
 atmosphere();far_city();box(0,4,-.2,35,60,.20,moder)
 # quarried wet paving, perspective and broken reflected pools
 for j in range(66):
  y=-13+j*.44;off=(j%2)*.43
  for i in range(21):
   x=-9+i*.85+off;box(x,y,R.uniform(.001,.014),.825,.419,R.uniform(.010,.019),pave)
 # narrow receding street to left; tall side buildings in violet shade
 for j,(x,y,w,d,h,mt) in enumerate([(-6.7,-3,4.7,6.4,8.7,coral),(-6.8,3.5,4.4,6.9,7.6,sand),(-6.5,10,4.0,6.2,8.35,plaster),(-6.5,16,4.1,5.3,6.9,sand),(7.3,-2,4.3,11,8.9,coral),(7.2,10,5.5,7.9,6.3,sand)]):
  box(x,y,0,w,d,h,mt);box(x,y,h-.13,w+.16,d+.16,.20,lime)
  side=1 if x<0 else -1
  for yy in [y-d*.3,y+d*.24]:
   sideX=x+side*(w/2+.06)
   for row in [1,4.2,6.45]:
    if row>h-1:continue
    box(sideX,yy,row,.09,1.1,1.45,wood);box(sideX+side*.055,yy,row+.07,.03,.94,1.30,glow if ((j+int(row))%3==0) else glass)
    for v in [-.4,.4]:box(sideX+side*.09,yy+v,row,.09,.19,1.44,teal)
    for k in [.45,.95]:box(sideX+side*.093,yy,row+k,.025,1.02,.028,wood)
  for k in [3,6]:box(x,y,k,w+.13,d+.08,.1,mt)
  # Shadowed groundfloor service entrance, paneled timber, jambs and metal studs.
  sideX=x+side*(w/2+.06);Y=y-.45
  box(sideX,Y,.04,.12,1.38,2.59,lime);box(sideX+side*.095,Y,.06,.10,1.19,2.47,teal)
  for ry in [-.28,.28]:
   for row0 in [.22,1.10]:box(sideX+side*.159,Y+ry,row0,.054,.45,.66,nav if row0<.5 else teal)
  for jj in range(5):box(sideX+side*.16,Y-.49+jj*.24,2.03,.035,.16,.28,glass)
  for dy in [-.53,.53]:cyl((sideX+side*.18,Y+dy,.2),(sideX+side*.18,Y+dy,2.28),.022,wood)
  box(sideX+side*.18,Y+.39,1.01,.055,.064,.12,gold)
  box(sideX+side*.14,Y,.02,.38,1.49,.14,lime)

 # hero café at bend, staggered neighbors
 for x,y,w,h,mt in [(2.0,6.7,6.2,7.15,sand),(6.2,7.45,2.17,6.2,coral),(-2.4,13,2.4,6.75,plaster),(3.6,14,5.7,7.2,coral)]:
  d=3.8;box(x,y+d/2,0,w,d,h,mt);box(x,y+d/2,h-.13,w+.24,d+.18,.22,lime);box(x,y+d/2,h+.09,w+.13,d+.08,.095,terra)
  for i in range(int(w/.28)):
   if i%2==0:box(x-w/2+i*.28+.15,y+.06,h+.22,.25,.35,.25,mt)
 # hero warm recessed storefront, two arched bays and brass screens
 for xx in [.38,2.15,3.94]:
  arch(xx,6.61,.14,1.47,2.7,glow,lime)
  for k in [-.48,0,.48]:box(xx+k,6.565,.17,.045,.045,2.22,wood)
  for k in [.55,1.43,2.12]:box(xx,6.548,k,1.48,.060,.05,wood)
  grille(xx,6.522,.28,1.38,.82,wood)
 # Silhouettes of etched tea glasses and café crockery inside each amber bay.
 for xx in [.38,2.15,3.94]:
  box(xx,6.53,1.15,1.36,.059,.055,wood)
  for k in range(6):
   X=xx-.58+k*.213;h=R.uniform(.14,.28)
   lathe(X,6.505,1.20,[(0,.036),(h,.056)],gold,10)
   lathe(X,6.505,1.20+h*.76,[(0,.054),(.021,.055)],cream,10)
  cyl((xx,6.54,2.56),(xx,6.54,2.21),.011,iron)
  lathe(xx,6.52,2.04,[(0,.17),(.12,.10),(.18,.045)],gold,12)
 box(2.14,6.48,2.95,5.85,.14,.30,teal)
 make_sign(2.15,6.60,3.65,4.52,.57)
 awning(2.14,6.41,3.46,6.15,1.13)
 for xx in [.36,2.1,3.9]:win(xx,6.62,4.34,1.05,1.52,teal,xx<.5,True)
 # hero roof flue, gutter and unmistakable planters
 for xx in [-.56,.0,2.7,3.2,4.78]:pot(xx,6.97,7.25,.65,True,True)
 box(4.65,7.9,7.15,.38,.5,.66,coral);box(4.65,7.9,7.80,.48,.58,.09,terra)
 path([(4.88,6.51,6.99),(4.88,6.51,3.85),(4.99,6.42,3.5),(4.99,6.42,.44),(5.1,6.25,.18)],.057,nav)
 for xx in [-1.0,4.99]:lantern(xx,6.54,2.27,1.03)
 # small pavement café furniture kept off street travel lanes
 for xx,yy in [(1.18,5.83),(3.43,5.82)]:
  cyl((xx,yy,.04),(xx,yy,.79),.045,iron);lathe(xx,yy,.76,[(0,.44),(.05,.42)],wood)
  for d in [-1,1]:stool(xx+.49*d,yy-.22,.04,.85)
  lathe(xx+.13,yy-.06,.81,[(0,.066),(.15,.09),(.16,.072)],cream,12)
  point('Window spill',(xx,5.5,1.6),175,(1,.54,.25),.7)
 for xx in [-.70,4.75]:pot(xx,5.83,.04,1.56,True,True)
 win(-2.42,12.98,4.25,.9,1.2,nav,True,True)
 arch(-2.4,12.94,.06,1.36,2.64,teal,sand)
 cord(-4.4,5.27,1.23,5.34);cable((-4.52,-3.5,7.7),(4.98,6.5,5.7),.8,.017);cable((-4.45,-3.4,7.35),(5.0,6.45,5.58),.67,.012)
 # framed left façade: tile stripe and wall-mounted old clock instead of a generic blank slab
 for i in range(19):
  for j in range(4):
   Y=-6+i*.31; Z=.62+j*.28;box(-4.31,Y,Z,.09,.295,.265,tile if (i+j)%3 else nav)
 point('Blue-reflected paving',(-2.9,-2,2.4),75,(.24,.57,.79),1.8)
 anchors.update({'cafe_window':proj((2.1,6.45,2.14)),'roof_water_source':proj((2.7,6.98,7.45))})
def terrace():
 camera((-.08,-6.54,2.06),(0,.5,1.18),28 if a.format=='H' else 22)
 if a.format=='V':camera((-.1,-8.0,2.6),(0,.6,1.48),27)
 atmosphere();far_city();box(0,21,-6.1,70,30,.13,blue);box(0,1,-.33,12,15,.33,roofmat)
 # stained terracotta slabs with slight tone variation in a staggered running bond
 floorm=[shader('Terrace clay '+str(i),c,d,2.5,.15,.44) for i,(c,d) in enumerate([('a77a64','c19a7c'),('af8269','cda98b'),('a17f72','baa28e'),('b08c74','d5b396')])]
 for j in range(25):
  for i in range(18):box(-6+i*.75+(j%2)*.375,-6.1+j*.49,.004,.739,.481,.012,R.choice(floorm))
 # low parapet; visual sky and Moroccan rooftops fill upper third
 box(0,3.42,.02,12,.29,.93,sand);box(0,3.42,.94,12.10,.48,.115,lime)
 for i in range(34):box(-6+i*.36+.18,3.405,1.06,.351,.46,.06,teal if i%3 else tile)
 # inset cobalt zellige horizontal diamond frieze
 for i in range(77):
  X=-6+i*.156+.08;face([(X-.076,3.265,.42),(X,3.26,.525),(X+.076,3.265,.42),(X,3.26,.315)],tile if i%3 else nav)
 # wood pergola frame dressing left upper corner, warm practical and hanging stems
 for x in [-3.75,-2.44]:
  box(x,2.5,.03,.15,.17,3.4,wood);box(x,.25,3.28,.13,4.75,.19,wood)
 box(-3.11,-1.7,3.23,1.53,.16,.20,wood)
 for j in range(12):box(-3.10,-1.51+j*.37,3.47,1.69,.13,.078,wood)
 lantern(-2.48,2.42,2.07,.96)
 # layered satiny distant rooftops and distinctive minaret rim, one close building edge
 box(-4.25,6.8,0,3.0,3.2,4.62,coral)
 win(-4.15,5.17,2.37,.88,1.27,nav,True,True)
 box(4.9,7.9,0,2.35,3.1,3.5,plaster);win(4.83,6.32,1.82,.95,1.05,teal)
 area('Warm stair door spill',(-3.8,.4,2.1),(.53,1.1,.45),230,(1,.55,.28),2.7)
 # deep left grouping, varied handmade planter families
 for x,y,s,b in [(-2.72,2.4,1.54,True),(-2.15,2.57,.91,False),(-2.55,1.8,.68,True),(-1.82,2.77,1.06,True),(2.49,2.68,1.05,True),(2.98,2.33,1.43,True),(3.48,2.65,.81,False)]: pot(x,y,.025,s,True,b)
 # story pot placed from a solved screen mark. Keep small succulent sprigs off aperture.
 u,v=(.75,.66) if a.format=='H' else (.80,.69)
 scale=1.34;z=.46*scale+.02
 xx,yy,_=ground(u,v,z);pot(xx,yy,.026,scale,False)
 mint(xx,yy,.427*scale+.026)
 # decorative indigo band and hand-painted sage zigzag
 lathe(xx,yy,.026+scale*.245,[(0,.264*scale),(.065*scale,.286*scale)],teal)
 for i in range(24):
  a0=i*2*math.pi/24;a1=(i+1)*2*math.pi/24;zm=.026+.27*scale
  p=[(xx+.279*scale*math.cos(an),yy+.279*scale*math.sin(an),zm+scale*height) for an,height in [(a0,-.015),((a0+a1)/2,.032),(a1,-.015)]]
  path(p,.008,cream)
 actor=(.53,.82) if a.format=='H' else (.50,.80);w=ground(*actor,.021)
 anchors.update({'feet':proj(w),'feet_world':w,'pot_lip_center':proj((xx,yy,z)),'pot_bottom_center':proj((xx,yy,.026)),'pot_lip_world':(xx,yy,z),'recommend_actor_height':.57 if a.format=='H' else .39})
 # rainwater drain and thin stained channel leads toward parapet, not into actor
 stripx=xx+.45
 anchors['drain_center']=proj((stripx+.044,yy+.4,.052));anchors['pot_soil']=proj((xx,yy,.423*scale+.026))
 for i in range(5):box(stripx+.022*i,yy+.4,.029,.013,.24,.023,iron)
 an=-.50
 flow=[(xx+math.cos(an)*r*scale,yy+math.sin(an)*r*scale,h*scale+.026) for h,r in [(.452,.325),(.422,.338),(.386,.329),(.346,.295),(.25,.269),(.14,.235),(.035,.204)]]
 flow += [(xx+.36,yy-.21,.043),(xx+.49,yy-.12,.044),(xx+.50,yy+.12,.045),(stripx+.044,yy+.40,.053)]
 anchors['overflow_path']=[proj(v) for v in flow]
 # high laundry at far LEFT only; keeps full center reveal clear
 cable((-4.2,3.72,3.48),(-1.43,3.92,2.83),.15,.009,wood)
 for k,(xx2,ww,zz2,mt) in enumerate([(-3.8,.46,3.27,cream),(-3.23,.40,3.11,red),(-2.77,.34,2.98,tile)]):
  face([(xx2,3.72,zz2),(xx2+ww,3.73,zz2-.07),(xx2+ww-.03,3.8,zz2-.65),(xx2+.03,3.83,zz2-.61)],mt)
def batch():
 for name,(vv,ff) in batches.items():
  mesh=bpy.data.meshes.new(name);mesh.from_pydata(vv,[],ff);mesh.update();ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob);mesh.materials.append(bpy.data.materials[name])
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast';scene.view_settings.exposure=.10
(street if a.scene=='street' else terrace)();batch()
name='exterior_'+a.scene+'_'+a.format
if a.scale!=100:name+='_preview'
if a.mint_crop:
 assert a.scene=='terrace' and a.scale==100
 scene.render.use_border=True;scene.render.use_crop_to_border=True
 scene.render.border_min_x=.55 if a.format=='H' else .54;scene.render.border_max_x=.965
 scene.render.border_min_y=.12;scene.render.border_max_y=.55
 name+='_mintpatch'
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=94;scene.render.filepath=str(OUT/(name+'.jpg'))
# restrained lens bloom limited to glowing practicals
scene.use_nodes=True;n=scene.node_tree.nodes;n.clear();r=n.new('CompositorNodeRLayers');g=n.new('CompositorNodeGlare');g.glare_type='FOG_GLOW';g.quality='MEDIUM';g.threshold=1.9;g.size=7;g.mix=-.77;end=n.new('CompositorNodeComposite');scene.node_tree.links.new(r.outputs['Image'],g.inputs['Image']);scene.node_tree.links.new(g.outputs[0],end.inputs[0])
(OUT/(name+'.json')).write_text(json.dumps({'shot':a.scene,'format':a.format,'dimensions':[scene.render.resolution_x,scene.render.resolution_y],'anchors':anchors,'generator':'Blender 4.3 · Cycles · parametric Houma phase 2'},indent=2));print('READY_TO_RENDER:',name,flush=True)
if a.metadata_only:sys.exit(0)
if a.blend or a.blend_only:
 output=scene.render.filepath;scene.render.filepath='//renders/'+name+'.jpg'
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(name+'.blend')),compress=True);scene.render.filepath=output
if not a.blend_only:bpy.ops.render.render(write_still=True)
