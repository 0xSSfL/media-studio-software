# Imported 2026-12-25 from Free Delivery canonical snapshot (619-entry final-source.zip,
# sha256 459beed5...), path/config adaptations only; see docs/FREE-DELIVERY-INTEGRATION.md.
"""Free Delivery / Dar Houma. Original editable stairwell on the Phase 2 café material kit.
blender -b -t 3 -P source/p3_stair_world.py -- --setup    # .blend, all projected anchors
blender -b -t 3 -P source/p3_stair_world.py -- stair_H --samples=12
python source/exterior_finish.py art/raw/p3_stair_H.png art/p3_stair_H.jpg --scene terrace
"""
import bpy, sys, math, json, random
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import sys as _sys;_sys.path.insert(0,str(Path(__file__).resolve().parent))
import config as _config
ROOT=_config.assets_root() or Path(__file__).resolve().parents[1]; OUT=_config.art_dir()
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
# Use the tracked café's geometry library and original material/texture construction only.
cf=ROOT/'source/cafe_build.py'
env={'__file__':str(cf),'__name__':'houma_stair_shared'}
exec(compile(cf.read_text().split('# Floors and main plaster volume.')[0],str(cf),'exec'),env)
globals().update({k:v for k,v in env.items() if k in ('scene','mesh','box','plane_wall','line','rod','lathe','ball','plant','graymat','imat','emit','plaster','floorpaint','tile','windowpaint','teal','sage','blue','ivory','sand','wood','worn','dark','brass','copper','white','clay','brick','green','green2','lit','glint','rd')})
r=random.Random(937);world=bpy.data.worlds.new('Courtyard sky');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.67,.76,.9,1);world.node_tree.nodes['Background'].inputs[1].default_value=.38;scene.world=world
scene.view_settings.exposure=0
scene.cycles.samples=int(next((i.split('=')[1] for i in args if i.startswith('--samples=')), '12'));scene.cycles.use_denoising=False;scene.cycles.max_bounces=3
scene.render.threads_mode='FIXED';scene.render.threads=int(next((i.split('=')[1] for i in args if i.startswith('--threads=')),'3'));scene.render.resolution_percentage=int(next((i.split('=')[1] for i in args if i.startswith('--pct=')),'100'))
chalk=graymat('soft limewash · hand-burnished umber', '#d2aa82',.88,0,5); peach=graymat('reddish khôl plaster','#c18c6e',.86,0,14)
stone=graymat('honey sandstone nosing','#ccaa83',.76,0,18); mortar=graymat('chalked warm mortar','#c7ba9c',.82,0,28); terracotta=graymat('unsealed handmade terra cotta','#b27154',.81,0,13)
dTeal=graymat('green painted timber / recess','#274f4b',.52,0,9); sea=graymat('hand-painted turquoise','#568079',.55,0,21); terr=graymat('clay finish','#925944',.85,0,22)
shade=graymat('interior shadow','#253b40',.94); lmk=graymat('limestone highlight','#e4cfab',.82,0,23); chest=graymat('cedar warmth','#825236',.53,0,11)
# Architectural mesh helpers
def rect(n,x1,x2,z1,z2,y,m,uv=None):
 if uv is None: uv=(.025+(x1+3.31)*.056,.025+(z1+.31)*.105,.025+(x2+3.31)*.056,.025+(z2+.31)*.105)
 return plane_wall(n,x1,x2,y,z1,z2,m,uv)
def profile(n,pts,y,depth,m):
 vs=[(x,y,z) for x,z in pts]+[(x,y+depth,z) for x,z in pts];N=len(pts)
 return mesh(n,vs,[tuple(range(N)),tuple(reversed(range(N,2*N)))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)],m)
def polywall(n,pts,y,m,uvrate=(.16,.31)):
 return mesh(n,[(x,y,z) for x,z in pts],[tuple(range(len(pts)))],m,[(.025+(x+3.31)*.056,.025+(z+.31)*.105) for x,z in pts])
def mark(n,x,y,z,text,sz,m):
 cv=bpy.data.curves.new(n,'FONT');cv.body=text;cv.size=sz;cv.align_x='CENTER';cv.align_y='CENTER';cv.extrude=.002;cv.bevel_depth=.001
 obj=bpy.data.objects.new(n,cv);scene.collection.objects.link(obj);obj.location=(x,y,z);obj.rotation_euler=(math.pi/2,0,0);cv.materials.append(m);return obj
def arch(x,zbase,w,jamb,rise,N=28):
 h=w*.5
 return [(x-h,zbase),(x-h,zbase+jamb)]+[(x-h*math.cos(math.pi*i/N),zbase+jamb+rise*(math.sin(math.pi*i/N)**.83)) for i in range(1,N)]+[(x+h,zbase+jamb),(x+h,zbase)]
def curved(n,pts,y,rad,m):return line(n,[(x,y,z) for x,z in pts],rad,m)
def area(n,p,t,power,col,size):
 l=bpy.data.lights.new(n,'AREA');l.energy=power;l.color=col;l.shape='DISK';l.size=size;o=bpy.data.objects.new(n,l);scene.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
def sun(n,p,t,power,col,ang):
 l=bpy.data.lights.new(n,'SUN');l.energy=power;l.color=col;l.angle=math.radians(ang);o=bpy.data.objects.new(n,l);scene.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
# Single visible real opening and baked shadows of the arch's physical thickness.
BY=1.75; X0=-3.30; X1=13.50;ZH=8.5; ax=-.05;aw=2.36
archA=arch(ax,-.03,aw,2.27,1.13)
rect('left plaster wall',X0,ax-aw/2,-.24,ZH,BY,plaster); rect('stair wall from centre return',ax+aw/2,X1,-.24,ZH,BY,plaster)
for j,(a,b) in enumerate(zip(archA[1:-2],archA[2:-1])):
 polywall('voussoir spandrel %02d'%j,[a,b,(b[0],ZH),(a[0],ZH)],BY,plaster)
for a,b in zip(archA,archA[1:]):
 mesh('recessed arch reveal',[(a[0],BY,a[1]),(b[0],BY,b[1]),(b[0],BY+.38,b[1]),(a[0],BY+.38,a[1])],[(0,1,2,3)],peach)
curved('deep sandstone arch surround',archA,BY-.05,.155,stone);curved('limewashed arch bead',archA,BY-.16,.057,lmk)
# Outside passage contains dimensional returns in front of the old plate-painted street beyond.
rect('far glimpsed Phase 2 medina',-3.45,2.9,-.1,4.9,5.1,windowpaint,(0,0,1,1));box('return in blue shade',(-1.57,3.0,1.74),(.26,2.8,3.55),dTeal,.03)
box('inner right arch return',(1.42,2.95,2.11),(.30,2.5,4.26),peach,.025)
for i in [-1.73,1.55]:box('street-side curb',(i,3.55,.12),(.32,3.1,.23),stone,.025)
# Dado band on main wall (following staircase, not through the open arch).
STEP=.2; first=.79;width=.43;end1=first+6*width;start2=5.50;end2=start2+6*width
segments=[(-3.4,first,0,'base')]+[(first+i*width,first+(i+1)*width,(i+1)*STEP,'lower_%d'%(i+1)) for i in range(6)]+[(end1,start2,1.20,'midpoint')]+[(start2+i*width,start2+(i+1)*width,1.20+(i+1)*STEP,'upper_%d'%(i+1)) for i in range(6)]+[(end2,13.6,2.40,'landing')]
def floor_band(xl,xr,z,label,front=-.86,back=1.78):
 # bodies are genuine slabs with visible support side walls; UV scale in world metres, constant across landings.
 box('stair core / '+label,((xl+xr)/2,(front+back)/2,(z-.30)/2), (xr-xl,back-front,z+.30),sea,.009)
 faceh=max(0,z+.26); rect('carcasse painted face / '+label,xl+.002,xr-.002,-.285,z-.065,front-.006,sea)
 # 2 courses on the supporting face: fine register near the top, not a full-screen repeated carpet.
 h=min(.32,faceh)
 if h>.08:
  rect('zellige inlay / '+label,xl+.003,xr-.003,z-h-.072,z-.072,front-.015,tile,(xl*.79,.236,xr*.79,.236+h*.79))
 if z>.32:box('lower chalk line '+label,((xl+xr)/2,front-.019,z-h-.079), (xr-xl,.019,.032),ivory,.004)
 box('bullnose / '+label,((xl+xr)/2,(front+back)/2-.025,z-.034),(xr-xl+.022,back-front+.08,.068),stone,.018)
 if label.startswith('lower') or label.startswith('upper'):
  # narrow terracotta finish cuts across depth, and an ivory worn leading corner.
  pass
 Z=z+.002; mesh('tile top / '+label,[(xl,front,Z),(xr,front,Z),(xr,back,Z),(xl,back,Z)],[(0,1,2,3)],floorpaint,[(xl*.48,front*.68),(xr*.48,front*.68),(xr*.48,back*.68),(xl*.48,back*.68)])
 if xr>1.5:
  L=max(xl,1.37);R=xr
  if R>L:
   rect('painted sage wall skirting / '+label,L,R,z+.012,z+.43,BY-.025,sage)
   rect('narrow geometric upper wall border / '+label,L,R,z+.302,z+.414,BY-.035,tile,(L*.76,.445,R*.76,.532))
   box('wall limestone capping '+label,((L+R)/2,BY-.039,z+.462),(R-L+.012,.085,.078),lmk,.015)
for xl,xr,z,label in segments:floor_band(xl,xr,z,label)
mesh('lower foreground paving',[(X0-10,-32,-.29),(X1+10,-32,-.29),(X1+10,-.84,-.29),(X0-10,-.84,-.29)],[(0,1,2,3)],floorpaint,[(0,0),(9.5,0),(9.5,9.8),(0,9.8)])
# Rear stair rail curves, with wall brackets and lower wrought-iron details; front of walking lane stays clear.
railpts=[(.48,.84),(.74,.84),(3.25,2.07),(3.50,2.09),(5.30,2.09),(5.45,2.11),(8.0,3.32),(8.28,3.34)]
curved('hand-polished cedar continuous handrail',railpts,1.45,.055,chest)
curved('fine light stripe along upper handrail',[(x,z+.041) for x,z in railpts],1.44,.017,worn)
for x,z in [(.7,.84),(1.55,1.24),(2.5,1.70),(3.45,2.09),(4.55,2.09),(5.42,2.11),(6.35,2.53),(7.54,3.095),(8.18,3.34)]:
 line('square handrail wall bracket',[(x,1.44,z-.05),(x,1.47,z-.17),(x,1.69,z-.21)],.016,blue);box('forged bracket fixing',(x,1.703,z-.205),(.076,.035,.090),brass,.01)
# Upper door / layered traditional joinery; plaque is a separate editable object.
dx=9.;dz=2.405;ww=1.58;jamb=1.71;rise=.74
a=arch(dx,dz,ww,jamb,rise);profile('shade inside upper door',a,BY-.057,.042,shade);curved('upper arch limestone frame',arch(dx,dz,ww+.208,jamb+.01,rise+.10),BY-.09,.14,stone);curved('upper arch creamy plaster bevel',arch(dx,dz,ww+.144,jamb+.01,rise+.065),BY-.178,.04,lmk)
profile('oil-painted cedar arch / door 21',arch(dx,dz+.025,ww-.10,jamb-.035,rise-.03),BY-.14,.04,dTeal)
for i in range(9):
 XX=dx+(i-4)*.157
 top=dz+jamb+rise*max(.0,(1-((XX-dx)/(.77))**2))**.415-.065
 box('hand-planed vertical door board %02d'%i,(XX,BY-.169,(dz+.085+top)/2),(.147,.045,top-dz-.085),sea if i in (0,3,8) else teal,.009)
for z in [.38,1.38]:
 box('raised horizontal joinery',(dx,BY-.196,dz+z),(1.37,.05,.085),dTeal,.014)
for side in [-1,1]:
 for zz in [.34,.61,.91,1.26,1.66]:
  ball('stud with patina',(dx+side*.60,BY-.223,dz+zz),.021,brass,(1,.52,1))
ball('knocker fixing',(dx+.34,BY-.238,dz+1.02),.059,brass,(1,.57,1))
ring=[(dx+.34+.069*math.cos(j*math.tau/30),BY-.278,dz+.945+.095*math.sin(j*math.tau/30)) for j in range(31)];line('brass door knocker',ring,.012,brass)
box('worn threshold at 21',(dx,1.43,dz+.018),(1.75,.54,.075),lmk,.034)
px=dx;pz=dz+1.82
box('door number 21 / frame',(px,BY-.233,pz),(.550,.073,.325),brass,.036);box('glazed enamel number plaque',(px,BY-.276,pz),(.509,.048,.288),ivory,.030);mark('door 21 editable numerals',px,BY-.307,pz,'21',.244,dTeal)
# Two hammered brass lanterns set into the wall at different heights.
def lantern(x,y,z,s):
 rod('wall peg',(x,y,z+.45*s),(x,y-.34*s,z+.45*s),.023*s,blue)
 Y=y-.32*s
 rod('hanging chain',(x,Y,z+.46*s),(x,Y,z+.29*s),.012*s,brass)
 lathe('hexagonal cedar top',x,Y,z-.2*s,[(.064*s,0),(.164*s,.10*s),(.158*s,.39*s),(.065*s,.47*s),(.025*s,.5*s)],brass,6,False)
 lathe('milk-glass lantern core',x,Y,z-.105*s,[(.160*s,0),(.144*s,.285*s)],lit,6,False)
 for j in range(6):
  A=j*math.tau/6
  rod('individual lantern muntin',(x+math.cos(A)*.166*s,Y+math.sin(A)*.166*s,z-.114*s),(x+math.cos(A)*.15*s,Y+math.sin(A)*.15*s,z+.185*s),.011*s,brass)
lantern(1.62,BY-.03,3.31,.86);lantern(7.73,BY-.03,4.40,1.0)
# Recessed lattice window; asymmetric plant softens architecture, never crossing actor lanes.
wx=4.04;wz=3.64
profile('arched blue opening above midpoint',arch(wx,wz,.87,.63,.42),BY-.023,.04,shade);curved('plaster arch of vent',arch(wx,wz,.97,.63,.49),BY-.058,.085,stone)
for q in [-2,-1,0,1,2]:
 xx=wx+q*.14;zz=.63+.37*math.sqrt(max(0,1-(q*.14/.42)**2))
 rod('vertical forged grille bar',(xx,BY-.095,wz+.012),(xx,BY-.095,wz+zz),.016,blue)
for j in [0.28,.61]:
 rod('grille crossbar',(wx-.39,BY-.096,wz+j),(wx+.39,BY-.096,wz+j),.018,brass)
box('grille window sill',(wx,BY-.11,wz-.008),(1.1,.27,.10),lmk,.022)
plant(10.35,1.0,2.404,1.95);plant(10.82,1.20,2.404,1.15);plant(-.73,1.24,.006,1.52)
# One simple folded saffron towel on upper rail at edge, a character trace rather than stage clutter.
slip=graymat('saffron woven cloth','#ad7154',.9,0,52)
box('corner shelf above boots',(11.03,1.57,3.43),(.85,.34,.075),worn,.017)
lathe('tea glass left out',10.82,1.50,3.47,[(.035,0),(.049,.126),(.053,.13)],glint)
# Repeating overhead timber casting real shade over upper wall only. No foreground elements overlap players.
for i in range(9):
 x=-2.5+1.78*i
 box('open rooftop cedar joist',(x,.60,6.95),(.16,4.05,.29),chest,.027)
 if i%2==0:box('hand-cut timber corbel',(x,1.49,6.73),(.24,.55,.32),worn,.028)
for i in range(19):
 x=-2.7+i*.87
 if i%3!=1:box('split bamboo cover',(x,-.22,7.14),(.06,2.25,.07),worn,.012)
line('loose upper lamp cable',[(-1.7,1.53,5.5),(2.45,1.50,5.32),(5.18,1.53,5.62),(9.22,1.50,6.44),(12,1.53,6.59)],.011,blue,'BEZIER')
# High wash with warm sun from upper left and a soft, cooler bounced key from camera left.
sun('midafternoon sun / over courtyard',(-6,-3,11),(2.0,1.3,0),2.35,(1,.82,.62),3.3)
area('warm opening',(-3.7,-4,6.8),(3.5,1.2,2.5),530,(1,.80,.59),5.2);area('cool courtyard bounce',(7.6,-4.4,4.7),(5.5,.3,2.8),410,(.74,.86,1),5.8)
# Side pergola: real slats out of the carry lane, banded shadow cast by sun onto left plaster.
for i in range(15):
 x=-4.1+i*.335
 line('bamboo lath / side pergola',[(x,-.55,6.36),(x+.37,.55,6.34),(x+.71,1.52,6.29)],.048 if i%4 else .08,wood)
line('cedar runner / pergola',[(-4,-.3,6.3),(1.1,-.30,6.32)],.11,chest)
# Bougainvillea on upper external return. Individually modelled leaves and bracts catch the late sun.
leafA=graymat('bougainvillea / midnight leaf','#426650',.76,0,9);leafB=graymat('bougainvillea / sun leaf','#778754',.74,0,11);rose=graymat('bougainvillea / bracts','#ad4e68',.74,0,8);rose2=graymat('bougainvillea / shell pink','#ce7775',.78,0,8)
for k in range(11):
 ends=[(11.3+r.uniform(-.25,.4),1.35+r.uniform(-.13,.14),2.57),(11.24+r.uniform(-.4,.4),1.61,3.75+r.uniform(-.35,.45)),(11.0+r.uniform(-.75,.5),1.54,4.60+r.uniform(-.46,.75))]
 line('twisting flowering stock',ends,.016 if k<3 else .010,wood,'BEZIER')
 if k<2: continue
 a=Vector(ends[1]);b=Vector(ends[2])
 for i in range(12):
  P=a.lerp(b,i/11);sign=(-1)**i;theta=r.uniform(-1,1); d=Vector((sign*r.uniform(.09,.22),r.uniform(-.12,.08),r.uniform(.08,.19)));side=Vector((-.37*d.z,.009,.37*d.x))
  mesh('paper leaf', [P,P+d*.43+side,P+d,P+d*.53-side],[(0,1,2,3)],leafB if i%3==0 else leafA)
  if i<6 or i%2:continue
  for q in range(3):
   aa=q*math.tau/3+r.uniform(-.25,.25);E=Vector((math.cos(aa)*.053,-.018,math.sin(aa)*.062));S=Vector((-.43*E.z,0,.43*E.x));M=P+d
   mesh('paper flower bract',[M,M+E*.46+S,M+E,M+E*.52-S],[(0,1,2,3)],rose if i%4 else rose2)
# Real shutters in the shaded alley glimpse; narrow courtyard colors previously painted in Phase 2 sit farther behind.
gx=-.38; gz=.88
box('neighbouring window recess in passage',(gx,4.92,gz+.48),(.83,.12,.94),dTeal,.025)
for q in range(2):
 XX=gx+(-1 if q==0 else 1)*.59
 box('sun-bleached shutter in view through arch',(XX,4.78,gz+.48),(.31,.13,.90),sea,.024)
 for i in range(7):box('cedar shutter louvre',(XX,4.70,gz+.13+i*.105),(.28,.055,.030),teal,.004)
for xx in [gx-.27,gx,gx+.27]:rod('slender inner window bar',(xx,4.81,gz+.045),(xx,4.81,gz+.91),.016,brass)
box('nearby windowsill in passage',(gx,4.75,gz),(.98,.42,.11),stone,.021)
# Independent camera framing. H and V share architecture, not a crop of a horizontal plate.
cams={}
def camera(n,target,distance,pitch,yaw,scale):
 d=bpy.data.cameras.new(n);d.type='ORTHO';d.ortho_scale=scale;d.sensor_fit='AUTO';o=bpy.data.objects.new(n,d);scene.collection.objects.link(o);t=Vector(target);p=math.radians(pitch);a=math.radians(yaw);o.location=t+Vector((math.sin(a)*math.cos(p),-math.cos(a)*math.cos(p),math.sin(p)))*distance;o.rotation_euler=(t-o.location).to_track_quat('-Z','Y').to_euler();cams[n]=o
camera('stair_H',(5.35,-.14,2.32),16,6.0,.0,11.62)
camera('stair_mid_H',(4.44,-.14,2.335),14,6.0,-1.8,6.39)
camera('landing_H',(8.68,0.,3.79),13,8.0,-8.,6.22)
camera('landing_21_H',(9.,1.52,4.13),9,3.7,-6.5,2.60)
camera('stair_V',(5.13,-.2,2.89),19,9,-3,10.38)
camera('stair_lower_V',(2.28,-.15,2.17),15,6.5,-2.3,7.50)
camera('stair_upper_V',(6.83,-.15,3.34),15,7.0,-2.8,7.62)
camera('stair_mid_V',(4.43,-.16,2.74),15,6.5,-3,5.15)
camera('landing_V',(8.92,-.15,3.90),14,8,-7.2,5.64)
def project(c,p):
 v=world_to_camera_view(scene,c,Vector(p));return [round(v.x,6),round(1-v.y,6)]
def walkpoint(c,n,x,z,y=-.15):
 return dict(name=n,world_xyz=[round(x,4),y,round(z,4)],uv=project(c,(x,y,z)),person_1m65_head_uv=project(c,(x,y,z+1.65)))
# Named editable collections for studio handoff, with literal tread supports accessible to any DCC importer.
groupnames=['01 · Masonry & finish','02 · Treads and landings','03 · Timber rail','04 · Door 21','05 · Windows & shade','06 · Plants','07 · Fixtures','08 · Lighting','09 · Cameras']
groups={n:bpy.data.collections.new(n) for n in groupnames}
for coll in groups.values():scene.collection.children.link(coll)
for obj in list(scene.objects):
 name=obj.name.lower()
 if obj.type=='CAMERA':i=8
 elif obj.type=='LIGHT':i=7
 elif any(z in name for z in ('door','knocker','stud with','threshold at','etched','upper arch','glazed enamel','number plaque','upper door')):i=3
 elif any(z in name for z in ('mint','pot','flower','bougain','paper leaf','leaf','stock','clay pot')):i=5
 elif any(z in name for z in ('rail','bracket')):i=2
 elif any(z in name for z in ('pergola','lath','bamboo','joist','corbel','arch','opening','grille','window','shutter','neighbour','windowsill')):i=4
 elif any(z in name for z in ('lantern','peg','chain','glass','tea ','shelf','cable')):i=6
 elif any(z in name for z in ('stair core','bullnose','tile top','carcasse','zellige inlay','chalk line','skirting','border /','wall limestone')):i=1
 else:i=0
 groups[groupnames[i]].objects.link(obj)
 for coll in list(obj.users_collection):
  if coll!=groups[groupnames[i]]:coll.objects.unlink(obj)
for xl,xr,z,label in segments:
 obj=bpy.data.objects.get('stair core / '+label)
 if obj:
  obj['houma_support_name']=label;obj['houma_x_min_m']=xl;obj['houma_x_max_m']=xr;obj['houma_elevation_m']=z;obj['houma_action_lane_y_m']=-.15
scene['houma_camera_contract']='p3_stair_anchors.json / top-left UV, metres, actual projected supports'
scene['houma_episode']='Free Delivery / maintained local production copy'
catalog={}
for n,c in cams.items():
 H=n.endswith('_H');W,Hh=(1920,1080) if H else (1080,1920);scene.render.resolution_x=W;scene.render.resolution_y=Hh;scene.camera=c;bpy.context.view_layer.update()
 mid=walkpoint(c,'middle_sofa_centre',4.44,1.2);spts=[walkpoint(c,label,max(.5,min(10.6,(xl+xr)/2)),z) for xl,xr,z,label in segments];ends=[walkpoint(c,'middle_sofa_left',3.48,1.2),walkpoint(c,'middle_sofa_right',5.29,1.2)]
 landing=[walkpoint(c,'landing_left',8.20,2.4),walkpoint(c,'landing_centre',9.18,2.4),walkpoint(c,'landing_right',10.06,2.4)]
 catalog[n]={'size':[W,Hh],'convention':'top-left normalized UV, all walking support marks recorded on y=-0.15m; world XYZ metres, Z up','steps':spts,'supports':[{'name':label,'x_interval':[round(xl,3),round(xr,3)],'z':round(z,3),'front_uv':[project(c,(xl,-.15,z)),project(c,(xr,-.15,z))],'physical_nosing_front_uv':[project(c,(xl,-.86,z)),project(c,(xr,-.86,z))]} for xl,xr,z,label in segments],'middle_sit_mark':mid,'middle_sofa_ends':ends,'landing_stand_marks':landing,'door21_mark_uv':project(c,(px,BY-.307,pz))}
(OUT/'p3_stair_anchors.json').write_text(json.dumps(catalog,indent=2))
scene.camera=cams['stair_H'];scene.render.resolution_x=1920;scene.render.resolution_y=1080
if '--setup' in args:
 bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'p3_stair_world.blend'),compress=True);print('saved editable environment and all anchors')
raw=OUT/'raw';raw.mkdir(exist_ok=True)
for n in [a for a in args if a in cams]:
 scene.camera=cams[n];H=n.endswith('_H');scene.render.resolution_x,scene.render.resolution_y=(1920,1080) if H else (1080,1920);scene.render.filepath=str(raw/('p3_'+n+'.png'));bpy.ops.render.render(write_still=True)
