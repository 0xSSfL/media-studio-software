from direction import *
from PIL import ImageDraw
def apply(M,N):
 if N==4:
  stamp=M.label
  def label(im,txt,x,y,w,h,**kw):
   f=F()
   if txt==M.SIDI and 1383<=f<1407:
    q=ease(f,1383,1406);x=1033-123*q;y=264+61*q
   if txt==M.SIDI and 875<=f<1420:
    if 889<=f<896:
     q=ease(f,889,895)
     x+=(1033-x)*q;y+=(273-y)*q;kw['tilt']=-4+22*q;w-=22*q
    if 896<=f<1383:
     # Leave a curled edge, retaining the true shoulder-wrist vector.
     w,h=63,21
     kw['tilt']=max(-21,min(24,kw['tilt']))+10*hold(f,896,898,899,904)
    if 1383<=f<1390:
     q=1-ease(f,1383,1390)
     x+=(1033-x)*q;y+=(264-y)*q;kw['tilt']=-4+25*q;w-=22*q
   return stamp(im,txt,x,y,w,h,**kw)
  M.label=label
 if N in (5,6):
  L=M if N==5 else M.lunch
  bread=L.bread
  def eat(im,x,y,w,bite=0):
   f=F() if N==5 else 1236
   if w==74:
    x,y=loaf(f)
    bite=f>=398
    if f>416:
     sc=L.factor(im);pen=ImageDraw.Draw(im)
     for a,b in [(773,367),(784,364),(780,363)]:pen.ellipse(((a-2)*sc,(b-1)*sc,(a+1)*sc,(b+1)*sc),fill='#e3b072')
   bread(im,x,y,w,bite)
  L.bread=eat
def loaf(f):
 u=hold(f,367,392,400,426)
 return 750-60*u,352-75*u
def take(p,f):
 if 356<=f<437:
  u=hold(f,356,368,425,437)
  x,y=loaf(f)
  if 367<=f<426:
   p.grips['right']=(x+21,y+7);p.kinds['right']='grip';p.wrist['right']=0
  else:
   a,b=p.hands['right'];p.hands['right']=(a+(x+21-a)*u,b+(y+7-b)*u)
  if 388<=f<406:
   p.blink=max(p.blink,hold(f,389,395,397,404))
   p.mouth=hold(f,388,391,394,399)*.5
  p.head+=5*hold(f,375,393,397,408)
def F():
 import __main__
 return __main__.F
