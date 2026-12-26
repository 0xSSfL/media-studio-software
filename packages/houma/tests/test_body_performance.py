import math,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'dot'))
from body_performance import BodyPose,geometry
from dataclasses import replace

class BodyPerformanceTests(unittest.TestCase):
 def setUp(self):
  self.p=BodyPose((800,780),((760,960),(840,960)),2,-1,3,((-40,190),(40,190)),(0,0),-4,(.5,.2),'neutral')
 def test_separate_shoulder_and_hip_controls(self):
  g=geometry(self.p);shoulder=geometry(replace(self.p,shoulder_roll=18));hip=geometry(replace(self.p,hip_roll=9));self.assertEqual(g[0],shoulder[0]);self.assertNotEqual(g[2],shoulder[2]);self.assertNotEqual(g[0],hip[0]);self.assertEqual(g[2],hip[2])
 def test_spine_rotates_chest_head_without_sliding_feet(self):
  a=geometry(self.p);b=geometry(replace(self.p,spine=20));self.assertNotEqual(a[1],b[1]);self.assertNotEqual(a[4],b[4]);self.assertEqual(a[-1],b[-1]);self.assertEqual(a[5],b[5]);self.assertEqual(a,geometry(self.p))
 def test_mirror_uses_declared_world_feet(self):
  for direction in [-1,1]:
   p=replace(self.p,direction=direction);g=geometry(p)
   for local,world in zip(g[-1],p.feet):
    self.assertAlmostEqual(local[0]*p.scale*direction+p.pelvis[0],world[0]);self.assertAlmostEqual(local[1]*p.scale+p.pelvis[1],world[1])
 def test_ik_exact_and_unreachable_is_rejected(self):
  g=geometry(self.p)
  for limbs,length in [(g[5],120),(g[6],103)]:
   for a,b,c in limbs:self.assertAlmostEqual(math.dist(a,b),length);self.assertAlmostEqual(math.dist(b,c),length)
  with self.assertRaises(ValueError):geometry(replace(self.p,wrists=((500,500),(0,190))))
 def test_dimensions_are_character_specific(self):
  from body_performance import BodyDimensions
  d=BodyDimensions(leg_upper=130,leg_lower=125,arm_upper=111,arm_lower=110,torso=165)
  g=geometry(self.p,d);self.assertAlmostEqual(math.dist(g[5][0][0],g[5][0][1]),130);self.assertAlmostEqual(math.dist(g[6][0][1],g[6][0][2]),110);self.assertNotEqual(g[1],geometry(self.p)[1])
  with self.assertRaises(ValueError):BodyDimensions(leg_upper=0)
 def test_director_can_choose_independent_limb_branches(self):
  a=geometry(self.p);b=geometry(replace(self.p,arm_poles=(1,1),leg_poles=(1,-1)))
  self.assertNotEqual(a[6][1][1],b[6][1][1]);self.assertEqual(a[6][1][2],b[6][1][2]);self.assertNotEqual(a[5][0][1],b[5][0][1]);self.assertEqual(a[5][0][2],b[5][0][2]);self.assertEqual(a[-1],b[-1])
  with self.assertRaises(ValueError):replace(self.p,leg_poles=(0,1))
if __name__=='__main__':unittest.main()
