# Imported 2026-12-25 from Free Delivery canonical snapshot (619-entry final-source.zip,
# sha256 459beed5...), path/config adaptations only; see docs/FREE-DELIVERY-INTEGRATION.md.
"""Free Delivery · programmable native shot environments. Run commands in p3_street_README.
Uses the frozen Phase 2 world-builder's materials, primitive mesh batching, windows,
awning rails, floor projection and in-scene packed original Arabic café sign.
"""
from pathlib import Path
# Import the Phase 2 geometry library without executing either original shot.
shared=(Path(__file__).parent/'exterior_world.py').read_text().split("scene.view_settings.view_transform=")[0]
shared=shared.replace("choices=['street','terrace']","choices=['street','alley']").replace('scene.render.threads=4','scene.render.threads=2')
exec(compile(shared,'exterior_world.py (Phase 2 geometry API)','exec'),globals())
from math import sin,cos,pi
scene.render.threads=2
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.05
rose=shader("Marrakech rose · breathable lime",'a95647','eba180',1.34,.20)
iv=shader("Repaired honey limestone",'b4956d','e7cba2',2.9,.19)
blu=shader("Majorelle stone and cobalt undercoat",'245265','4c86a0',5,.16)
glz=[shader('Fez ceramic '+str(i),c,d,6,.035,.29) for i,(c,d) in enumerate([('154c50','286965'),('245761','46817e'),('376767','588a76'),('293e56','496578')])]
wallshadow=shader("Excavated blue lime",'374c56','758077',1.5,.24)
cedar=shader('Waxed carved cedar','5d392b','ac7951',7,.20)
oldgold=shader("Hammered brass trim",'83613b','c29b60',7,.12,.36,.35)
recess=shader('Deep cedar and sage reveal','263e3c','47634e',3,.11)
slabs=[shader('Stone slab '+str(i),c,d,2,.13,.66) for i,(c,d) in enumerate([('907764','bba18b'),('a08977','cbb39b'),('a48974','c4a78a'),('9a847a','baaa97'),('927968','b6a087')])]
shutter=shader('Café bottled-green enamel','174a40','39705b',4,.16,.45)
cracks=shader('Quiet exposed terracotta','bd805f','cda27c',5,.18)
jars=[gold,terra,tile,cream,nav]
def plaque(x,y,z,s,tt):
 # object coordinates conform to the same wall face as the cladding; real type and screws.
 box(x,y,z-.13*s,.43*s,.058,.26*s,wood)
 box(x,y-.041,z-.118*s,.405*s,.040,.236*s,shutter)
 for sign in [-1,1]:
  box(x+sign*.186*s,y-.069,z-.106*s,.012*s,.016,.212*s,oldgold)
  box(x,y-.069,z+sign*.102*s,.385*s,.016,.013*s,oldgold)
  for sign2 in [-1,1]:
   lathe(x+sign*.165*s,y-.073,z+sign2*.081*s,[(0,.007*s),(.007*s,.007*s)],gold,7)
 data=bpy.data.curves.new('Enamel numerals '+tt,'FONT');data.body=tt;data.align_x='CENTER';data.align_y='CENTER';data.size=.209*s;data.extrude=.002
 ob=bpy.data.objects.new('Address '+tt,data);bpy.context.collection.objects.link(ob);ob.rotation_euler=(pi/2,0,0);ob.location=(x,y-.083,z);data.materials.append(cream)
def floor():
 box(0,2,-.14,26,35,.14,moder)
 for j in range(39):
  Y=-9+j*.54
  for i in range(27):
   X=-12+i*.91+(j%2)*.455
   # Unequal, lightly cambered coursed paving.
   zz=R.uniform(.007,.016)
   box(X,Y,0,.892+R.uniform(-.006,.006),.526,zz,R.choice(slabs))
 for i in range(7):
  box(-4.15+i*.09,-1.04,.016,.037,.29,.010,iron)
def frieze(x0,x1,y,z,h):
 # Alternating glazed lozenges and ivory star insets, repeated only along solid facade.
 if x1<=x0:return
 box((x1+x0)/2,y,z,x1-x0,.075,h,recess);step=.21
 count=max(1,round((x1-x0)/step));sx=(x1-x0)/count
 for row in range(3):
  sz=(h-.15)/3
  for i in range(count):
   xx=x0+(i+.5)*sx;zz=z+.055+(row+.5)*sz;m=glz[(i*3+row+int(x0*8))%len(glz)]
   box(xx,y-.044,zz-sz*.467,sx*.955,.022,sz*.94,m)
   if row!=1 or i%2: continue
   yf=y-.061;dd=min(sx,sz)*.39
   face([(xx-dd,yf,zz),(xx,yf,zz-dd*.76),(xx+dd,yf,zz),(xx,yf,zz+dd*.76)],iv)
   h2=dd*.55
   face([(xx-h2,yf-.002,zz),(xx,yf-.002,zz-h2*.76),(xx+h2,yf-.002,zz),(xx,yf-.002,zz+h2*.76)],shutter)
 box((x0+x1)/2,y-.012,z+h-.033,x1-x0,.105,.07,iv);box((x0+x1)/2,y-.019,z+.003,x1-x0,.091,.040,oldgold)
def facade(x0,x1,y,h,m):
 box((x0+x1)/2,y+.275,.0,x1-x0,.55,h,m)
def lintel(x,y,z,w,h,m):
 box(x,y+.275,z,w,.55,h,m)
def curve_on_wall(x,y,pts,r,m):path([(x+xx,y,zz) for xx,zz in pts],r,m)
def curved_cap(x,y,r,spr,rise,ceiling,m,depth=.55):
 # Real opening: load-bearing spandrel is tessellated *outside* the vault, never a black overlay.
 for i in range(48):
  x1=-r+2*r*i/48; x2=-r+2*r*(i+1)/48
  h1=spr+rise*math.sqrt(max(0,1-(x1/r)**2));h2=spr+rise*math.sqrt(max(0,1-(x2/r)**2))
  face([(x+x1,y,h1),(x+x2,y,h2),(x+x2,y,ceiling),(x+x1,y,ceiling)],m)
  face([(x+x1,y+depth,h1),(x+x2,y+depth,h2),(x+x2,y,h2),(x+x1,y,h1)],m)
def vault_ring(x,y,r,spr,rise,band,m,m2):
 for j in range(29):
  a0=pi*j/29+.007;a1=pi*(j+1)/29-.007;vv=[]
  for dr,ang in [(0,a0),(band,a0),(band,a1),(0,a1)]:vv.append((x+(r+dr)*cos(ang),y,spr+(rise+dr)*sin(ang)))
  face(vv,m2 if j%4==1 else m)
 for f in [-1,1]:
  box(x+f*(r+band/2),y+.04,0,band,.125,spr,m)
  for j in range(1,6):box(x+f*(r+band/2),y-.033,spr*j/6,band+.018,.018,.014,wood)
def cedar_door(x,y,w,h):
 r=w/2;spr=h-r;arch(x,y,.035,w,h,cedar,iv)
 for i in range(12):
  xx=-r*.95+(i+.5)*(1.9*r/12);hh=spr+math.sqrt(max(0,r*r-xx*xx))
  box(x+xx,y-.033,.06,w*.071,.052,hh-.075,wood if i in (0,5,6,11) else cedar)
 for d in [-1,1]:
  for zz in [.30,.83,1.44]:
   X=x+d*w*.244;ww=.344*w;hh=.375 if zz<1.3 else .32
   for s in [-1,1]:
    box(X+s*ww/2,y-.075,zz,.026,.038,hh,wood); box(X,y-.075,zz+(s+1)*hh*.5,ww,.038,.026,wood)
   for k in (-1,1):curve_on_wall(X,y-.103,[(.13*k,zz+.17),(.0,zz+.31),(-.13*k,zz+.17),(.0,zz+.06)],.011,oldgold)
  for zz in [.22,.77,1.27,1.83]:box(x+d*w*.39,y-.088,zz,.05,.025,.04,gold)
  X=x+d*.10;cyl((X,y-.088,1.14),(X,y-.16,1.14),.027,gold)
  curve_on_wall(X,y-.175,[(cos(2*pi*i/18)*.058,1.08+sin(2*pi*i/18)*.068) for i in range(19)],.013,gold)
 # fanlight sunburst.
 for i in range(9):
  th=.16*pi+(i/8)*.68*pi
  cyl((x,y-.077,spr+.04),(x+r*.9*cos(th),y-.077,spr+.9*r*sin(th)),.014,gold)
def stripes(x,y,z,width,depth):
 for i in range(22):
  s=width/22;X=x-width/2+i*s;Y=y-depth;q=z-.38;mt=cream if i%2 else shutter
  face([(X,y,z),(X+s,y,z),(X+s,Y,q),(X,Y,q)],mt)
  coords=[(X+s*j/8,Y-.018,q-.095-.065*sin(pi*j/8)) for j in range(9)]
  face([(X,Y,q),(X+s,Y,q)]+coords[::-1],mt)
 for f in [-1,1]:
  cyl((x+f*width/2,y,z-.87),(x+f*width/2,y-depth,z-.38),.019,iron)
def street3():
 if a.format=='H':camera((0,-9.25,1.85),(0,0,1.25),32.5)
 else:camera((.25,-12.45,1.82),(.25,0,2.39),22.4)
 floor(); D=-2.22;C=2.12;L=.66;Rt=3.66
 # Real opening with thick returns, soffit and distinct interior perspective.
 facade(-12,L,0,7.3,rose);facade(Rt,11.5,.0,7.3,rose);lintel(C,0,2.73,Rt-L,4.57,rose)
 box(L-.003,1.5,0,.12,3.1,2.73,recess);box(Rt+.003,1.5,0,.12,3.1,2.73,recess);box(C,1.48,2.70,3.,3.,.09,cedar)
 box(C,3.38,0,3.19,.21,2.8,recess);box(C,1.4,-.004,3.1,3.75,.029,roofmat)
 for xx in [L+.08,Rt-.08]: box(xx,-.055,.01,.135,.22,2.73,shutter)
 box(C,-.073,2.58,Rt-L+.19,.20,.15,shutter)
 for x0,x1 in [(-10,D-.88),(D+.88,L-.05),(Rt+.05,10)]:frieze(x0,x1,-.049,.02,1.16)
 cedar_door(D,-.121,1.42,2.39);box(D,-.215,.015,1.83,.47,.105,iv);box(C,-.12,.015,3.18,.29,.065,iv)
 S21=(D-.96,1.68) if a.format=='H' else (D,2.68);plaque(S21[0],-.122,S21[1],1.28,'21');plaque(.56,-.144,1.04,1.24,'12')
 # Recessed café counter, lit return, mint jars and trays; open delivery space remains legible.
 box(C+.18,2.29,.06,2.54,.47,.76,cedar);box(C+.18,2.28,.80,2.67,.59,.082,oldgold)
 for xx in [1.48,2.08,2.68,3.25]:box(xx,2.029,.15,.44,.027,.50,shutter)
 for zz in [1.02,1.49,1.97]:
  box(C,3.02,zz,2.65,.47,.047,cedar)
  for j in range(9):
   xx=C-1.12+j*.276;mt=jars[(j+int(zz*10))%len(jars)]
   ht=.16+R.uniform(0,.085);lathe(xx,2.96,zz+.05,[(0,.047),(.035,.073),(ht*.78,.08),(ht,.048),(ht+.026,.035)],mt,14)
 for xx in [1.58,2.78]:
  cyl((xx,2,2.71),(xx,2,2.21),.012,iron)
  lathe(xx,2,2.09,[(0,.17),(.105,.094),(.148,.025)],oldgold,14);point('Amber under café lamp',(xx,2,2.04),45,(1,.58,.23),.23)
 box(C,-.052,3.03,3.86,.11,.45,shutter);make_sign(C,-.085,3.041,3.75,.424)
 stripes(C,-.135,2.96,3.70,.92)
 win(-4.36,-.018,3.14,.94,1.32,teal,False,True);win(D+.10,-.009,3.40,1.0,1.42,teal,False,True)
 win(C-.62,-.014,3.83,.73,1.15,teal,False,False);win(C+.69,-.014,3.83,.73,1.15,teal,False,True)
 win(4.97,-.027,3.17,.86,1.46,nav,False,True)
 for xx in [D-.65,D+.61,2.72,2.97]:pot(xx,-.52,3.33 if xx<0 else 3.74,.43,True,xx<0)
 for zz in [3.005,5.68]:box(-2.46,-.041,zz,4.52,.18,.071,iv)
 lantern(-.56,-.07,1.95,.71);lantern(Rt+.48,-.08,2.19,.78)
 for j in range(2):
  path([(-3.78+j*.08,-.152,6.1),(-3.78+j*.08,-.152,2.10),(-3.61+j*.08,-.18,1.91),(-3.61+j*.08,-.18,.44)],.026,oldgold if j==0 else nav)
 cable((-6,-.45,4.99),(5,-.23,5.19),.57,.017);cable((-5.9,-.49,4.89),(5.1,-.30,5.13),.46,.009)
 # laundry rope high enough to avoid all face/action lanes
 cable((-3.9,.01,5.42),(1.,-.07,5.67),.32,.008)
 for i,(xx,zz,mt) in enumerate([(-3.5,5.32,cream),(-2.92,5.25,teal),(-2.34,5.23,red)]):
  face([(xx,-.10,zz),(xx+.37,-.10,zz),(xx+.32,-.16,zz-.59),(xx+.022,-.17,zz-.56)],mt)
 for xx,ss in [(-4.88,1.23),(4.38,1.32)]:pot(xx,-.33,.03,ss,True,True)
 # paint-worn irregular fragments; clusters confined away from signs.
 for i in range(230):
  xx=R.uniform(-6.1,6.5);zz=R.uniform(1.19,4.64)
  if (L-.25<xx<Rt+.25 and zz<3.57) or abs(xx-D)<.96:continue
  if R.random()<.6 and zz>1.64:continue
  rad=R.uniform(.011,.05);ff=[(xx+rad*cos(q*pi/3)*R.uniform(.65,1.2),-.004,zz+rad*sin(q*pi/3)*.4*R.uniform(.5,1.3)) for q in range(6)]
  face(ff,cracks)
 anchors.update({k:proj(v) for k,v in {'door_21_threshold':(D,-.25,.10),'door_12_threshold':(C,-.19,.07),'sign_21':(S21[0],-.205,S21[1]),'sign_12':(.56,-.22,1.04),'wide_cafe_entry':(C,-.04,1.23),'shutter_right':(Rt,-.13,.97)}.items()})
def alley3():
 if a.format=='H':camera((0,-9.20,1.86),(0,0,1.25),32.5)
 else:camera((-.08,-8.40,1.81),(-.08,0,2.13),24.5)
 floor();X=-.079;r=.965;spr=1.57;rise=1.21
 facade(-10,X-r,0,8.0,rose);facade(X+r,10,0,8.0,rose);curved_cap(X,0,r,spr,rise,8.,rose,.85);vault_ring(X,-.055,r,spr,rise,.21,iv,sand)
 # second line crescent set geometry, lamps, flags, receding vaulted walls/cobblestones.
 for f in [-1,1]:
  box(X+f*(r+.10),2.55,.0,.21,5.,3.45,wallshadow);box(X+f*(r+.05),2.2,.03,.11,4.30,.49,nav)
 for j in range(25):
  a0=j*pi/25;a1=(j+1)*pi/25
  face([(X+r*cos(a0),.06,spr+rise*sin(a0)),(X+r*cos(a1),.06,spr+rise*sin(a1)),(X+r*cos(a1),4.4,spr+rise*sin(a1)),(X+r*cos(a0),4.4,spr+rise*sin(a0))],wallshadow)
 # Receding second arch reveals genuinely sunlit turning, not a painted void.
 X2=X+.24;R2=.66; Y=3.49
 facade(-1.5,X2-R2,Y,3.6,sand);facade(X2+R2,1.46,Y,3.60,sand);curved_cap(X2,Y,R2,1.25,.83,3.6,sand,.25);vault_ring(X2,Y-.022,R2,1.25,.83,.105,iv,iv)
 box(.2,7.16,0,4,.34,4.4,coral);box(-.34,6.95,.05,1.06,.04,2.32,shutter);box(.23,6.80,.02,.37,.68,.095,iv)
 win(.69,6.96,2.50,.56,1.09,teal,True);pot(.64,5.69,.02,.74,True)
 point('Warm bounced alley terminus',(.42,5.6,2.42),235,(1,.73,.47),1.30)
 area('Stripe into barrel',(-.56,1.7,2.8),(-.36,2.7,.02),20,(.54,.76,1),1.0)
 for x0,x1 in [(-7,X-r-.25),(X+r+.25,7)]:frieze(x0,x1,-.036,.025,1.12)
 # Left stone physically projects in front of the aperture lip.
 xx=X-r-.145;box(xx,-.105,.35,.27,.30,.34,blu);box(xx,-.121,.672,.291,.33,.044,iv)
 for i in range(3):face([(xx-.091+.071*i,-.264,.39),(xx-.068+.064*i,-.265,.51),(xx-.039+.071*i,-.266,.42)],glz[2])
 for f in [-1,1]:
  side=f;wallx=(-4.42 if f==-1 else 4.70)
  # actual edge wings, naturally throwing shadow on facade and alley floor, multiple depths.
  box(wallx,-1.2,0,.88,4.55,7.18,coral if f==-1 else plaster)
  inner=wallx-f*.46
  for yy in [-2.28,-.57]:
   box(inner,yy,.03,.08,1.0,.83,teal);box(inner,yy,2.3,.08,.78,.99,cedar)
   for dk in [-.22,0,.22]:box(inner-f*.04,yy+dk,2.34,.026,.036,.84,teal)
 win(-2.24,-.028,3.15,.91,1.39,teal,False,True);win(2.64,-.025,3.35,.91,1.25,nav,False,True)
 box(-2.75,-.10,2.69,2.62,.21,.12,iv)
 lantern(1.59,-.036,2.18,.91);lantern(X-.92,2.3,1.83,.46)
 pot(-3.68,-.23,.02,1.55,True,True);pot(3.72,-.22,.02,.93,True)
 for i in range(4):
  cable((-4.8,-2.3,5.38+.063*i),(3.78,.02,4.67+.049*i),.55+.036*i,.011)
 for i,(xx,mt) in enumerate([(-2.83,cream),(-2.24,terra),(1.76,teal)]):
  zz=4.94 if xx<0 else 4.49;face([(xx,-.92,zz),(xx+.38,-.92,zz-.04),(xx+.33,-1.07,zz-.62),(xx+.026,-1.04,zz-.57)],mt)
 for i in range(3):
  path([(2.05+i*.05,-.07,5.98),(2.05+i*.05,-.07,3.32),(1.93+i*.05,-.11,3.16),(1.93+i*.05,-.11,.33)],.022,nav)
 for i in range(180):
  xx=R.uniform(-4.0,4.0);zz=R.uniform(1.15,3.2)
  if abs(xx-X)<r+.26:continue
  rad=R.uniform(.005,.027);face([(xx-rad,-.007,zz),(xx,-.007,zz+rad*.5),(xx+rad*1.5,-.007,zz+rad*.18),(xx+rad*.5,-.007,zz-rad*.4)],cracks)
 inner=[(X-r,-.067,.02),(X+r,-.067,.02),(X+r,-.067,spr)]+[(X+r*cos(pi*j/60),-.067,spr+rise*sin(pi*j/60)) for j in range(1,61)]
 anchors.update({k:proj(v) for k,v in {'arch_left_jamb':(X-r,-.067,spr*.52),'arch_right_jamb':(X+r,-.067,spr*.52),'arch_threshold':(X,-.067,.02),'arch_crown':(X,-.067,spr+rise),'blue_chip_projecting_stone':(X-r-.145,-.264,.52)}.items()})
 anchors['aperture_top_left_origin']=[proj(v) for v in inner]
def skyline():
 # Above the landscape framing: a separate high-stage dressing lets the native portrait
 # see a finished neighbourhood silhouette, not the top edge of a modelling shell.
 if a.format!='V':return
 if a.scene=='street':
  for x,w,h in [(-5.4,4.4,7.45),(-1.47,3.42,7.31),(2.38,4.18,7.81),(6.5,4.02,7.38)]:
   box(x,.32,7.28,w,.63,h-7.28,rose);box(x,.23,h-.02,w+.09,.78,.115,iv);box(x,.23,h+.08,w+.15,.83,.065,terra)
  for xx in (-4.0,-3.36,3.84,4.15):pot(xx,.56,7.61 if xx<0 else 7.95,.62,True,True)
  cyl((2.68,.65,7.90),(2.68,.65,8.44),.015,iron);cyl((2.17,.65,8.31),(3.18,.65,8.31),.013,iron)
  for ii in range(7):cyl((2.29+.122*ii,.63,8.23),(2.29+.122*ii,.63,8.39),.008,iron)
  cable((-6,-.56,8.6),(6,-.58,8.37),.36,.014);cable((-6,-.56,8.54),(6,-.58,8.31),.36,.010)
  for xx in [-2.42,-1.67,1.64,2.52,3.32]:win(xx,-.026,5.95,.58,1.03,shutter,False,False)
 else:
  for x in (-2.1,2.04):win(x,-.04,5.22,.66,1.12,shutter,False,True)
  for zz in [4.89,7.41]:box(-.38,-.047,zz,8.1,.14,.064,iv)
def daylight():
 scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=color('c6d5e5');bg.inputs[1].default_value=.54
 bpy.ops.object.light_add(type='SUN',location=(-5,-6,10));o=bpy.context.object;o.name='Late morning sun / cedar and saffron';o.data.energy=3.35;o.data.color=(1,.85,.65);o.data.angle=.055;o.rotation_euler=Vector((.62,.89,-1.28)).to_track_quat('-Z','Y').to_euler()
 area('Blue sky bounce / open street',(3,-5,7),(0,0,1.3),270,(.66,.83,1),5)
def shade_skirts():
 # Off-camera projecting timbers cast weathered diagonal sun bars through the upper courtyard.
 for i in range(9):box(-5.69,-4.9+i*.53,5.16,3.64,.11,.12,cedar)
daylight();(street3 if a.scene=='street' else alley3)();skyline();shade_skirts();batch()
anchors['actor_feet']=[.5,.84];anchors['actor_feet_world']=ground(.5,.84,.020)
name='p3_'+a.scene+'_'+a.format
meta={'shot':a.scene,'format':a.format,'dimensions':[scene.render.resolution_x,scene.render.resolution_y],'normalized_coordinates':'top-left xy 0..1, before camera move','anchors':anchors,'generator':'Free Delivery recovery / Blender 4.3.2 / Cycles CPU / Phase 2 procedural geometry and Arabic fascia','samples':a.samples}
(OUT/(name+'.json')).write_text(json.dumps(meta,indent=2))
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=96;scene.render.filepath=str(OUT/(name+('_preview' if a.scale!=100 else '_raw')+'.jpg'))
if a.blend or a.blend_only:
 out=scene.render.filepath;scene.render.filepath='//'+name+'_raw.jpg';bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(name+'.blend')),compress=True);scene.render.filepath=out
if not(a.metadata_only or a.blend_only):bpy.ops.render.render(write_still=True)
