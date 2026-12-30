from direction import *
def perform(N,M,F,n,x,g,h,p):
 f=F
 if N==2:
  if n=='taher':
   u=max(hold(f,1010,1041,1091,1130),hold(f,1379,1393,1520,1540),hold(f,1588,1604,1650,1682))
   a,b=p.hands['right'];p.hands['right']=(a+(x-68-a)*u,b+(g-151-b)*u);p.wrist['right']*=1-u*.83
   glance(p,f,(1182,1190,1227,1247),(.99,.96),9)
   glance(p,f,(1414,1423,1441,1454),(-1,-.24),-5)
   glance(p,f,(1587,1598,1616,1625),(-1,-.34),-5)
   p.lean-=3.4*hold(f,1620,1633,1659,1690)
  elif n=='amin':
   glance(p,f,(1228,1235,1254,1271),(.96,.9),6)
   glance(p,f,(1440,1451,1461,1472),(-1,0),-4)
   if 1628<=f<1668:p.expr='deadpan'
 if N==4:
  if n=='amin':
   u=hold(f,910,942,1254,1294)
   if u and 'right' in p.hands:
    a,b=p.hands['right'];p.hands['right']=(a+6*u,b+51*u)
   glance(p,f,(1241,1250,1272,1280),(-.98,.96),-8)
   glance(p,f,(1280,1286,1296,1300),(-.8,0),-5)
   glance(p,f,(1312,1320,1374,1388),(.98,.92),10)
   if 1252<=f<1334:p.expr='tracking' if f<1318 else 'wince'
  if n=='hamza':
   glance(p,f,(907,914,956,967),(.98,.8),6)
   glance(p,f,(1192,1201,1248,1260),(.99,.78),5)
   if 1223<=f<=1298:p.expr='deadpan'
  if n in ('amin','hamza'):
   brace(p,f,1738+(n=='amin')*3,1760,1790,-1 if n=='amin' else 1,.036)
   glance(p,f,(1734,1744,1772,1782),(-.9 if n=='amin' else .9,.94),3)
 if N==5:
  if n=='hamza':
   glance(p,f,(353,365,395,406),(.8,.87),4)
   glance(p,f,(611,633,673,692),(.8,-.2),-4)
   glance(p,f,(1042,1053,1110,1132),(.15,.9),6)
   p.lean+=5.2*hold(f,1084,1101,1105,1112)
   if 1097<=f<1109:p.blink=max(p.blink,hold(f,1097,1100,1104,1109))
  if n=='amin':
   glance(p,f,(666,673,701,716),(-.5,.91),-4)
   glance(p,f,(1085,1096,1110,1122),(-.92,.86),-5)
 if N==6:
  if n in ('amin','hamza'):
   s=-1 if n=='amin' else 1
   brace(p,f,829,845,860,s,.029)
   brace(p,f,929,942,956,s,.019)
   glance(p,f,(829,839,848,855),(s*.95,.9),4*s)
   if f<24:p.lean+=s*5*hold(f,0,7,10,22)
def frame(M,N,F,x,y,z):
 if N==2:
  if 1208<=F<1292:x,y,z=739,317,1.8
  if 1605<=F<1670:x,y,z=682,312,1.72
 if N==4:
  if 873<=F<913:x,y,z=953,299,2.85
  if 913<=F<955:x,y,z=806,274,1.86
  if 1219<=F<1303:x,y,z=836,241,1.81
  if 1303<=F<1346:x,y,z=1010,221,2.24
  if 1362<=F<1424:x,y,z=929,301,2.55
  if 1735<=F<1802:x,y,z=804,255,1.65
 if N==5:
  if 359<=F<455:x,y,z=795,233,1.68
  if 1086<=F<1131:x,y,z=790,235,1.89
 return x,y,z
