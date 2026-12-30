import unittest, math, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'dot'))
from arm_performance import ArmPerformance
from contact_motion import solve_joint

class ArmPerformanceTests(unittest.TestCase):
    def test_pole_is_pose_owned_at_contact_boundary(self):
        p=ArmPerformance(-1)
        for bound in (None,-1,None):
            self.assertEqual(p.branch(1,bound),-1)
        a,c=(0,0),(90,140)
        old=solve_joint(a,c,103,103,1)
        new=solve_joint(a,c,103,103,p.branch(1,None))
        self.assertGreater(math.dist(old,new),100)
        self.assertEqual(new,solve_joint(a,c,103,103,p.branch(1,-1)))
    def test_conflicting_branch_rejected(self):
        with self.assertRaises(ValueError):ArmPerformance(-1).branch(1,1)
    def test_legacy_fallback(self):
        self.assertEqual(ArmPerformance().branch(1,None),1)
        self.assertEqual(ArmPerformance().branch(1,-1),-1)
    def test_wrist_shortest_arc(self):
        self.assertEqual(ArmPerformance(-1,0,170).angle(-170),170)
        self.assertAlmostEqual(ArmPerformance(-1,.5,170).angle(-170),180)
        self.assertAlmostEqual(ArmPerformance(-1,1,170).angle(-170),190)
    def test_invalid_control(self):
        for kwargs in ({'elbow_pole':0},{'open_amount':-1},{'open_amount':float('nan')},{'hand_angle':float('inf')}):
            with self.assertRaises(ValueError): ArmPerformance(**kwargs)
if __name__=='__main__': unittest.main()
