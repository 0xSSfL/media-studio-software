from common import *
from math import sqrt
def E(a,b,x):
 u=max(0,min(1,(x-a)/(b-a)));return u*u*(3-2*u)
def arc(t,keys):
 if t<=keys[0][0]:return V(keys[0][1:])
 if t>=keys[-1][0]:return V(keys[-1][1:])
 for i,k in enumerate(keys[:-1]):
  l=keys[i+1]
  if t>l[0]:continue
  p=V(k[1:]);q=V(l[1:]);h=l[0]-k[0];u=(t-k[0])/h
  m=(q-V(keys[i-1][1:]))*(h/(l[0]-keys[i-1][0])) if i else V((0,0,0))
  n=(V(keys[i+2][1:])-p)*(h/(keys[i+2][0]-k[0])) if i+2<len(keys) else V((0,0,0))
  return p.lerp(q,u*u*(3-2*u))+m*u*(1-u)**2-n*u*u*(1-u)
def R(x,a):return Q(x,rad(a))
def aim(x,y):return basis(x,y)
def transform(x,q):return M.Translation(x)@q.to_matrix().to_4x4()
names=[b.name for b in B];rest={n:r.data.bones[n].matrix_local.copy() for n in names}
parent={b.name:b.parent.name if b.parent else None for b in B}
D={n:rest[parent[n]].inverted()@rest[n] if parent[n] else rest[n] for n in names}
class Body:
 def __init__(self,local):
  self.l=local.copy();self.w={};self.refresh()
 def refresh(self):
  for n in names:self.w[n]=self.pre(n)@self.l[n]
 def pre(self,n):return self.w[parent[n]]@D[n] if parent[n] else D[n]
 def h(self,n):return self.w[n].translation.copy()
 def orient(self,n,q):
  self.l[n]=((self.pre(n).to_quaternion().inverted()@q).normalized()).to_matrix().to_4x4()
  self.refresh()
 def turn(self,n,q):self.orient(n,q@self.w[n].to_quaternion())
 def reset(self,n):self.l[n]=M.Identity(4)
 def arm(self,side,target,pole,hand):
  suf='.'+side;U='upperarm01'+suf;L='lowerarm01'+suf;W='wrist'+suf
  a,c,d=[self.h(n) for n in [U,L,W]];ab=(c-a).length;bc=(d-c).length;v=V(target)-a
  dst=min(ab+bc-.001,max(abs(ab-bc)+.002,v.length));err=abs(dst-v.length);v.normalize()
  i=(ab*ab-bc*bc+dst*dst)/(2*dst);p=V(pole);p-=v*p.dot(v);p.normalize()
  elbow=a+v*i+p*sqrt(max(0,ab*ab-i*i));w=a+v*dst
  self.turn(U,(c-a).rotation_difference(elbow-a))
  self.turn(L,(self.h(W)-self.h(L)).rotation_difference(w-self.h(L)))
  self.orient(W,hand@handq(side).inverted()@rest[W].to_quaternion())
  return err
 def fingers(self,side,hand,grip=0):
  for d in range(1,6):
   for j in range(1,4):self.reset(f'finger{d}-{j}.{side}')
  self.refresh()
  def digit(d,j,q):
   n=f'finger{d}-{j}.{side}'
   self.turn(n,hand@q @ hand.inverted())
  if side=='L':
   digit(1,1,R(Z,22*grip)@R(Y,26+9.98*grip))
   digit(1,2,R(Z,8*grip)@R(Y,-34*grip))
   digit(1,3,R(Y,-24*grip))
   for d in range(2,6):
    digit(d,1,R(Z,[0,0,6,0,-6,-11][d])@R(Y,-7+grip*[0,0,6,11.8,13,9.3][d]))
    digit(d,2,R(Y,grip*6))
  else:
   for d in range(3,6):
    digit(d,1,R(Y,-22-4*(d-3)))
    digit(d,2,R(Y,-43));digit(d,3,R(Y,-20))
   digit(1,1,R(Z,12)@R(Y,-7))
dock=V((-.082,.908,.656))
def prop(t):
 k=[(375,*dock),(382,-.064,.918,.732),(391,-.049,.814,.885),(402,-.011,.615,1.008),(414,-.036,.422,1.028),(424,-.053,.399,1.006),(436,-.058,.397,1.003),(444,-.055,.401,.997),(453,-.061,.404,1.006),(464,-.048,.427,.963),(475,-.059,.46,.885)]
 u=E(381,419,t)
 return arc(t,k),R(Z,-8-77*u)@R(X,78-28*u-4*E(451,475,t))
def left(t):
 pos,q=prop(t)
 grip=E(367,375,t)
 # Local X crosses the phone. The thumb folds onto the front rim.
 wrist=V((-.115-.089*(1-E(354,368,t)),.002,-.00279-.004*(1-grip)))
 return pos+q@wrist,q@R(Y,3)@R(X,180),grip
def right(t):
 pos,q=prop(t);qh=q@basis((-.63,.62,-.47),(.64,.63,0))
 tip=handq('R').inverted()@(baset('finger2-3.R')-basep('wrist.R'))
 h=.061-.036*E(423,438,t)-.025*E(438,443,t)+.068*E(446,456,t)
 wrist=pos+q@V((.010,-.014,.016996+h))-qh@tip
 return wrist,qh
def upper(o,t):
 # Local acting beats are distributed across the native spine.
 lean=arc(t,[(310,0,0,0),(326,1,5,-4),(334,0,3,0),(346,16,14,-5),(360,33,25,-34),(371,39,26,-36),(378,38,25,-35),(390,31,22,-26),(410,6,12,-4),(421,2,10,-2),(441,3,14,-1),(452,2,11,-2),(475,-5,6,-3)])
 yaw,pitch,roll=lean
 for n,w in zip(['spine05','spine04','spine03','spine02','spine01'],[.34,.26,.19,.14,.07]):
  o.turn(n,R(Z,yaw*w)@R(X,roll*w)@R(Y,pitch*w))
 hp=arc(t,[(221,-8,-10,0),(238,1,-5,2),(251,5,2,0),(267,7,5,-3),(295,0,10,0),(318,1,13,3),(329,8,16,0),(342,41,33,-4),(359,54,54,-6),(375,56,61,-4),(392,51,50,-3),(413,15,41,0),(428,8,43,-3),(443,9,48,-4),(453,8,43,-2),(475,6,24,3)])
 u=E(300,325,t)
 old=o.w['head'].to_quaternion()
 end=R(Z,hp.x)@R(Y,hp.y)@R(X,hp.z)@R(Z,90)@rest['head'].to_quaternion()
 change=(R(Z,hp.x)@R(Y,hp.y)@R(X,hp.z)@old).slerp(end,u)@old.inverted()
 if change.w<0:change.negate()
 for n,w in [('neck01',.2),('neck02',.17),('neck03',.16),('head',.47)]:o.turn(n,Q().slerp(change,w))
 if t>330:
  for c in 'LR':
   n='eye.'+c;orig=o.w[n].to_quaternion();look=prop(t)[0]-o.h(n)
   delta=(orig@Y).rotation_difference(look.normalized())
   o.turn(n,Q().slerp(delta,E(330,343,t)*(1-E(461,475,t))*.92))
def animate(o,t):
 upper(o,t)
 # Left brace, load, release. Arm begins clear of the nightstand.
 n='wrist.L';g=o.w[n].to_quaternion()@rest[n].to_quaternion().inverted()@handq('L')
 d=aim((-.47,-.882,-.048),(.87,-.47,0))
 k=arc(t,[(220,-.41,.672,.653),(238,-.407,.667,.656),(250,-.427,.604,.702),(261,-.555,.64,.5461)])
 if 261<t<=285:k=V((-.555,.64,.5461))
 if t>285:k=arc(t,[(285,-.555,.64,.5461),(295,-.544,.626,.586),(304,-.471,.568,.697),(317,-.235,.489,.676),(333,-.209,.461,.68)])
 u=E(289,320,t);hv=d.slerp(aim((.85,-.08,-.48),(.04,.96,-.18)),u)
 pole=V((.9,.38,-.045)).lerp(V((-.7,.5,-.6)),u)
 v=E(333,354,t)
 k=k.lerp(arc(t,[(333,-.209,.461,.68),(341,-.185,.553,.789),(352,-.255,.837,.76),(357,-.258,.922,.71)]),v)
 wk,wq,grip=left(t);z=E(344,358,t)
 k=k.lerp(wk,z)-X*(.027*E(344,351,t)*(1-E(353,360,t)));hv=hv.slerp(wq,z)
 pole=pole.lerp(V((-.6,.25,-1)),E(330,354,t)).lerp(V((-.55,.72,-1)),E(378,411,t))
 err=o.arm('L',k,pole,hv)
 for i in range(1,6):
  for j in range(1,4):
   nn=f'finger{i}-{j}.L';o.reset(nn)
 o.refresh()
 o.turn('finger1-1.L',hv@R(Y,-27)@hv.inverted())
 if t>=333:
  prev=o.l.copy();o.fingers('L',hv,grip)
  for nn in o.l:
   if nn.startswith('finger') and nn.endswith('.L'):o.l[nn]=prev[nn].to_quaternion().slerp(o.l[nn].to_quaternion(),v).to_matrix().to_4x4()
  o.refresh()
 er=0
 if 248<t<300:
  u=E(248,261,t)*(1-E(276,295,t))
  n='wrist.R'
  g=o.w[n].to_quaternion()@rest[n].to_quaternion().inverted()@handq('R')
  o.arm('R',o.h(n)+Z*(.014*u),V((-.6,-.6,.2)),g)
 if t>=310:
  n='wrist.R';g=o.w[n].to_quaternion()@rest[n].to_quaternion().inverted()@handq('R')
  old=o.h(n)
  wk,wq=right(t);u=E(386,424,t);v=E(310,327,t)
  anchor=arc(t,[(320,-.231,.197,.687),(338,-.216,.191,.68),(356,-.197,.235,.72),(374,-.184,.268,.728),(389,-.178,.207,.737),(405,-.104,.158,.886),(424,-.12,.234,1.13)])
  k=old.lerp(anchor,v).lerp(wk,u)
  k=k.lerp(V((-.13,.185,.76)),E(456,475,t))
  qr=g.slerp(aim((.95,.14,-.25),(.13,-1,.03)),v).slerp(wq,u)
  er=o.arm('R',k,V((-.72,-.64,-.8)),qr)
  prev=o.l.copy();o.fingers('R',qr)
  for nn in o.l:
   if nn.startswith('finger') and nn.endswith('.R'):o.l[nn]=prev[nn].to_quaternion().slerp(o.l[nn].to_quaternion(),E(383,417,t)).to_matrix().to_4x4()
  o.refresh()
  relax=E(463,475,t)
  if relax:
   for i,ang in [(1,-18),(2,-30),(3,-15)]:o.turn(f'finger2-{i}.R',qr@R(Y,relax*ang)@qr.inverted())
 return err,er
