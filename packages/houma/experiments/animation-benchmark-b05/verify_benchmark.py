"""Independent smoke/regression checks for the benchmark art and contact path."""
import unittest, math, copy
import numpy as np
import sequence as B
class ArtAndContact(unittest.TestCase):
 def test_registered_parts_remain_registered(self):
  r=B.F.P.R
  for char in ('asma','hiba','amina'):
   for side in ('left','right'):
    for kind in ('arm','leg'):
     seq=('shoulder','elbow','wrist') if kind=='arm' else ('hip','knee','ankle')
     for i,half in enumerate(('upper','lower')):
      k=f'{kind}-{side}-{half}'; im,p=B.F.P._part(char,k)
      v=np.asarray(r.attach(char)[seq[i+1]+'_'+side])-r.attach(char)[seq[i]+'_'+side]
      for pt in (np.asarray(p),np.asarray(p)+v):
       self.assertGreater(im.getpixel(tuple(np.rint(pt).astype(int)))[3],245)
      self.assertGreater(im.getbbox()[2]-im.getbbox()[0],35)
 def test_grip_slots_unchanged(self):
  for char in ('asma','hiba','amina'):
   for side in ('left','right'):
    for pose in ('open','grip'):
     k=f'hand-{side}-{pose}'
     old=B.F.P.R.PARTS[char,k];im,p=B.F.P._part(char,k)
     g=np.array(p)+np.array(old['grip_point_px'])-old['pivot_px']
     self.assertTrue(0<=g[0]<im.width and 0<=g[1]<im.height)
     self.assertGreater(im.getpixel(tuple(np.rint(g).astype(int)))[3],0)
 def test_explicit_grip_receipts(self):
  old=B.F.ground;maxres=[]
  def hook(im,n,x,g,h,p=None,flip=False,cin=None):
   r=old(im,n,x,g,h,p,flip,cin)
   if p:
    for k,v in p.grips.items():
     maxres.append(float(np.linalg.norm(np.asarray(v)-r['grips'][k])))
   return r
  try:
   B.F.ground=hook
   for t in (.38,.82,2.45,3.5,4.6,5.9,6.2,7.8,8.9,9.15,10.2,12.4,13.2):
    im,_=B.frame(t); self.assertEqual(im.size,(1920,1080))
  finally:B.F.ground=old
  self.assertGreater(len(maxres),10)
  self.assertLessEqual(max(maxres),3.0)
  print('Sampled hand goals:',len(maxres),'max logical-pixel residual:',round(max(maxres),3))
 def test_six_step_support_contacts(self):
  from PIL import Image
  e=[];steps=set()
  for i in range(58,119):
   t=i/24;x,p,stance=B.F.walk('asma',t,2.4,4.95,310,535,620,320,False)
   r=B.F.P.draw_actor(Image.new('RGBA',(1280,720)),'asma',x,620,320,p,False)
   for side,goal in p.feet.items():
    if stance[side]:e.append(float(np.linalg.norm(np.asarray(goal)-r['ankles'][side])))
   v=B.F.S.gait.track(B.F.P,'asma',t,2.4,4.95,[(310,620,320),(535,620,320)],False);steps.add(v['step'])
  self.assertEqual(len(steps),6);self.assertEqual(len(e),72);self.assertLess(max(e),4.)
  print('Stance targets:',len(e),'max logical-pixel residual:',round(max(e),3),'p95:',round(float(np.quantile(e,.95)),3))
 def test_shot_clock(self):
  assert B.CUTS[0][0]==0 and B.CUTS[-1][1]==B.DURATION
  for a,b in zip(B.CUTS,B.CUTS[1:]):self.assertEqual(a[1],b[0])
if __name__=='__main__':unittest.main(verbosity=2)
