from day_common import *
from action_library import finite_depth_walk
from plate_repairs import street_cinema,street_vendor
import s02_early
from bike_stage import draw_bike,bike_grip,bike_position,GRIP
T=Timeline(2);set_light(P,'terrace');cin=street_cinema()
from PIL import ImageChops
def keys(f,*pts):
 for a,b in zip(pts,pts[1:]):
  if f<=b[0]:return tuple(mix(x,y,e(f,a[0],b[0])) for x,y in zip(a[1:],b[1:]))
 return pts[-1][1:]
def blinkat(f,*ts):return max(0,max(1-abs(f-q)/3 for q in ts))
def plant(p,n,x,g,h,flip,stance):
 # Asymmetric standing support; the feet are stationary when hips shift.
 p.hip_roll=0
 for j,k in enumerate(['left','right']):
  sign=(2*j-1)*(-1 if flip else 1);a=anchor(n,x,g,h,k,flip)
  p.feet[k]=(a[0]+sign*stance,a[1])
  p.knees[k]=(sign,.2)
def shade():
 # Moving patches inside the existing sunlit wall only.
 m=Image.new('L',(W,H));d=ImageDraw.Draw(m)
 d.polygon([(516,0),(1170,0),(1174,288),(886,406),(540,346)],fill=170)
 d.polygon([(365,460),(940,520),(1250,700),(480,714)],fill=103)
 m=m.filter(ImageFilter.GaussianBlur(30))
 texture=cin.start().crop((567,190,834,351)).convert('L')
 texture=texture.resize((1320,760)).filter(ImageFilter.GaussianBlur(5))
 return m,texture.point(lambda x:min(60,max(0,(178-x)*.73)))
SHADOW,LEAF=shade()
def life(im,f):
 t=f/24
 dx=round(18+14*math.sin(t*1.38)+4*math.sin(t*2.4));dy=round(16+11*math.cos(t*1.4))
 s=ImageChops.multiply(SHADOW,LEAF.crop((dx,dy,W+dx,H+dy)))
 im.paste((80,39,26,255),(0,0,*im.size),mask_to(s,im))
 # Little errands in the distance. Actors cross out of sight around the
 # painted bend, never loop in view or walk through the shop jamb.
 s02_early.customer_actor(im,cin,f)
 for start,end,begin,finish,n,tint in [
 (640,1028,(395,248,48),(344,394,112),'hamza',(117,133,170)),
 (1385,1714,(505,415,126),(391,264,53),'hamza',(117,133,170))]:
  if start<=f<end:
   flip=begin[0]>finish[0]
   x,y,h,feet=finite_depth_walk(anchor,n,begin,finish,t,start/24,end/24,flip,.88)
   p=pose(T,n,f,'side',gaze=((-1 if flip else 1)*.9,.05),head=1.1*math.sin(t),feet=feet);p.mouth=0
   p=gait_pose(p,feet,n,x,y,h,flip,anchor)
   L.render_extra(im,cin,C,n,x,y,h,p,flip,tint)
def render(f):
 if f<608:return s02_early.render(f)
 assert 608<=f<2098
 im=stage(cin);t=f/24;id=T.preceding(f)['id'];street_vendor(im,cin);life(im,f);bike=draw_bike(im,f)
 # The shopkeeper spots the next bus and calls BEFORE Amin turns around.
 point=pulse(f,1873,1923,2007);customer=pulse(f,634,672,747)
 hp=pose(T,'hassan',f,'happy' if 1955<f<2006 else 'tracking',gaze=(.82,.4*customer-.21*point),head=5*customer+6*point,lean=4*point,shift=.016*point,squat=.01+.01*customer,hands={'right':(219+36*point,491-110*point-30*customer)},kinds={'right':'open'})
 actor(im,cin,'hassan',149,597,338,hp)
 if f<696:ax,af=walk('amin',427,558,650,440,t,25.91,28.90)
 elif f<2064:ax,af=558,{}
 else:ax,af=walk('amin',558,535,650,440,t,2064/24,T.fs/24,False,.95)
 # Gaze leads the examination of the brakes and the wheel. Weight follows the
 # thought. Hold a listening pose across the gap instead of resetting on cuts.
 look=pulse(f,1263,1336,1399);aside=pulse(f,1411,1488,1550);away=e(f,1896,1911)
 head,lean,shift,down=keys(f,(607,5,0,0,0),(627,9,2,.004,.009),(642,-4,-2,0,.004),(675,1,0,0,0),(712,5,6,.02,.022),(745,-3,-3,-.012,.013),(798,1,1,.009,.007),(868,4,-2,-.008,.007),(900,8,5,.018,.028),(924,-6,-6,-.021,.011),(943,3,-1,0,.022),(977,0,4,.017,.016),(1022,3,2,0,.009),(1086,-6,-4,-.016,.018),(1147,1,0,0,.01),(1171,6,6,.02,.022),(1238,0,-2,-.006,.009),(1283,2,1,.006,.01),(1325,7,9,.023,.033),(1356,11,13,.031,.049),(1391,2,-2,-.008,.013),(1477,-4,6,.018,.019),(1529,-7,-3,-.02,.016),(1578,6,3,.02,.02),(1647,-5,-3,-.011,.008),(1713,-2,0,0,.012),(1748,5,5,.017,.032),(1774,-3,-2,0,.009),(1834,-4,0,0,.012),(1897,1,2,.016,.014),(1918,-8,-8,-.024,.028),(1961,-3,-2,-.016,.012),(1996,-4,-4,0,.01),(2050,-2,1,0,0))
 ex='tracking'
 if 689<=f<713 or 889<=f<910 or 1754<=f<1776 or 1989<f<2006:ex='happy'
 elif 713<=f<776 or 910<=f<930 or 1776<=f<1830:ex='sheepish'
 if 935<=f<1021 or 1048<f<1090 or 1528<=f<1571:ex='sheepish'
 if 1215<f<1277 or 1380<f<1438:ex='deadpan'
 if f<642:ex='tracking'
 ap=pose(T,'amin',f,ex,gaze=(.97-1.97*away, .92 if f<640 else .95*look-.07),head=head,lean=lean,shift=shift,squat=down*.66,feet=af)
 ap.blink=blinkat(f,643,779,878,935,1064,1150,1281,1382,1431,1534,1629,1727,1825,1900,1991,2051)
 if 696<=f<2064:plant(ap,'amin',ax,650,440,False,0)
 ap.turn=.81-1.65*away
 rx,ry,angle=keys(f,(607,60,440,0),(632,60,443,0),(646,63,512,-3),(682,90,509,0),(712,126,385,-61),(734,123,414,-48),(771,98,504,0),(882,86,510,0),(913,142,452,-48),(950,60,465,47),(980,137,409,-53),(1005,152,462,-46),(1041,95,507,0),(1148,83,502,0),(1176,141,418,-74),(1215,85,493,1),(1282,82,507,0),(1318,146,412,-83),(1357,156,491,-39),(1398,79,506,0),(1529,80,506,0),(1559,60,461,33),(1581,133,442,-52),(1620,84,502,0),(1733,92,499,0),(1768,125,378,-104),(1790,122,352,-123),(1814,161,411,-78),(1843,80,507,0),(1921,65,482,20),(1980,82,509,0),(2005,125,446,-58),(2056,77,507,0))
 if f<654:
  shut=e(f,629,651)
  ap.grips={'right':(ax+60-20*shut,440+76*shut)}
  ap.kinds={'right':'grip'}
 elif f<670:
  release=e(f,653,669)
  free=af.swing*(1 if af.support=='right' else -.8)
  ap.hands={'right':(ax+mix(38.8,.145*440+.044*440*free,release),mix(502,650-.292*440-.035*440*free,release)-12*math.sin(release*math.pi))}
  ap.kinds={'right':'grip' if f<665 else 'fist'}
 elif f<2048:
  ap.hands={'right':(ax+rx,ry),'left':(ax-75-10*look,494-24*away)};ap.kinds={'right':'open','left':'grip'};ap.elbows={'left':(-.32,.86),'right':(.4,.94)}
 ap.wrist={'right':angle}
 # No borrowed profile/torso fragment and no mirrored bag jump. He looks
 # toward the bus, settles weight, takes the first real leftward steps, then
 # the next scene naturally cuts to boarding.
 flipped=False
 if f>=2048:
  u=e(f,2048,2058);ap.expr='tracking';ap.gaze=(-.97,.05);ap.head=-2-4*u;ap.lean=-1-3*u;ap.turn=-.9;ap.shift=-.018*u
  ap.hands={};ap.grips={};ap.kinds={};ap.feet=af
  if f<2064:plant(ap,'amin',ax,650,440,False,0)
 # Taher is on the deeper curb ground plane. Draw him first so his
 # near free-arm gesture can never overpaint closer Amin's face/body.
 err=None;ankles=None
 if f>=632:
  tx,g,h,feet=finite_depth_walk(anchor,'taher',(1210,394,390),(760,520,390),t,632/24,696/24,True,.90)
  # Open hands travel to a fixed handle. Never move the bicycle to meet them.
  grip=bike_grip(f);gx,gy=grip
  warn=pulse(f,1372,1401,1446);confide=pulse(f,1424,1480,1544)
  enjoy=pulse(f,778,810,844);decline=pulse(f,1019,1060,1127)
  glass=pulse(f,1298,1351,1398);listen=pulse(f,942,991,1030);send=pulse(f,1642,1696,1755)
  shy=pulse(f,1196,1237,1289)
  lean=1.3+2.4*enjoy-2.8*confide+2*decline+2*glass-1.9*send
  dh,dx=keys(f,(632,0,0),(693,4,0),(727,-5,-.007),(783,-2,0),(825,7,.009),(884,-3,0),(946,-5,-.006),(988,-1,0),(1049,6,.01),(1123,-4,0),(1212,-1,.006),(1242,6,.011),(1291,0,0),(1336,8,.006),(1378,3,0),(1401,-7,-.007),(1422,2,0),(1486,-6,-.005),(1541,0,0),(1624,-5,0),(1692,-4,-.004),(1761,0,0),(1849,-4,0),(1885,1,0),(1950,-4,-.003),(2050,0,0))
  focus=max(glass,shy,enjoy)
  tex='happy' if 730<f<785 or 952<f<997 or 1842<f<1870 else 'sheepish' if 1007<f<1082 or 1228<f<1268 else 'tracking'
  openx,openy,wa=keys(f,(630,76,464,0),(716,78,495,0),(781,74,491,0),(815,51,437,-37),(866,112,435,42),(896,73,494,0),(1010,75,494,0),(1054,124,375,112),(1078,131,398,100),(1127,61,475,-14),(1202,77,491,0),(1231,100,462,28),(1276,71,493,0),(1379,69,490,0),(1398,137,378,121),(1423,119,412,78),(1451,85,437,82),(1490,107,397,110),(1522,69,463,47),(1570,75,495,0),(1612,125,414,64),(1653,58,449,-29),(1699,148,399,107),(1749,81,493,0),(1815,78,498,0),(1852,122,407,103),(1882,73,493,0),(2098,72,490,0))
  tp=pose(T,'taher',f,tex,gaze=(-1+1.95*focus,.19+.75*focus),head=dh,lean=lean,shift=dx,squat=.006+.012*confide+.013*warn+.009*enjoy,grips={'left':(gx,gy)},wrist={'left':-85,'right':wa},hands={'right':(tx-openx*h/455,g+(openy-650)*h/455)},kinds={'left':'grip','right':'open'},feet=feet)
  tp.blink=blinkat(f,687,794,898,1006,1140,1223,1287,1375,1416,1518,1610,1657,1767,1880,1984,2070)
  tp.turn=-.95+1.4*focus
  if f>=696:
   # Plant at actual arrival. Reach remains inside the arm's available radius.
   tp.hip_roll=0
   for key in ('left','right'): tp.feet[key]=anchor('taher',760,520,390,key,True)
  tr=actor(im,cin,'taher',tx,g,h,tp,True)
  if f>=632:
   err=math.dist(tr['grips']['left'],grip)
   # The bar passes through the hand. Show the near knuckles over its leather.
   d=ImageDraw.Draw(im);X,Y=tr['grips']['left']
   line(d,(X-8,Y+1,X+9,Y-1),factor(im),fill='#371e16',width=6)
   for z in [-5,0,5]:line(d,(X+z-1,Y-3,X+z,Y+3),factor(im),fill='#77432b',width=3)
   ankles=tr['ankles']
 ar=actor(im,cin,'amin',ax,650,440,ap,flipped)
 if f<654:
  x,y=ar['grips']['right']
  tile=Image.new('RGBA',im.size);phone(tile,(x,y-11),42)
  seam=round(ar['neck'][1]+40)
  tile.paste((0,0,0,0),rect((0,seam,W,H),factor(im)));im.alpha_composite(tile)
 if f<670:ar['restamp'](im,'right')
 # Hold through reactions. The two-shot includes both the source and the response.
 x,y,z=keys(f,(607,432,386,2.21),(634,432,386,2.21),(653,640,359,1.01),(705,640,359,1.01),(764,742,395,1.33))
 if 783<=f<895:x,y,z=808,300,1.75
 if 895<=f<1028:x,y,z=693,408,1.41
 if 1028<=f<1150:x,y,z=745,320,1.65
 if 1150<=f<1292:x,y,z=701,388,1.47
 if 1292<=f<1385:x,y,z=keys(f,(1292,735,383,1.16),(1323,735,383,1.16),(1360,780,399,1.31))
 if 1385<=f<1528:x,y,z=keys(f,(1385,710,320,1.58),(1467,705,310,1.65))
 if 1528<=f<1605:x,y,z=586,354,1.77
 if 1605<=f<1714:x,y,z=716,389,1.44
 if 1714<=f<1889:x,y,z=685,393,1.10
 if 1889<=f:x,y,z=640,359,1.01
 return camera(im,x,y,z),dict(cue=id,bike_grip_error=err,ankles=ankles,amin=ar['ankles'],bike=bike)
