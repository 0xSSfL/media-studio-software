import math
import random
import unittest
import sys
from pathlib import Path

# Match existing Houma test convention: discover from package root, import dot helpers.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dot"))
from contact_motion import (FootGeometry, Phase, FootTrack, Transform, PropKey,
                            PropTrack, AnchorBinding, solve_joint, distance)


G = FootGeometry(ankle=(0., -28.), heel=(-20., 0.), toe=(40., 0.))

class ContactTests(unittest.TestCase):
    def test_planted_anchor_and_locked_roll(self):
        # Pivot from flat sole coordinates to toe, with no transform jump.
        track = FootTrack(G, [
            Phase(0, 12, "plant", G.heel, (100, 500), (100, 500), support="tile"),
            Phase(12, 18, "roll", G.toe, (160, 500), (160, 500), 0, 30, support="tile"),
        ], fps=24)
        for i in range(12):
            self.assertAlmostEqual(distance(track.sample(i).heel, (100, 500)), 0)
        for i in range(12, 19):
            self.assertAlmostEqual(distance(track.sample(i).toe, (160, 500)), 0)
            self.assertLessEqual(track.sample(i).heel[1], 500 + 1e-8)
        self.assertGreater(distance(track.sample(12).ankle, track.sample(18).ankle), 10)
        self.assertEqual(track.sample(18).support, "tile")

    def test_swing_release_land_and_ancestral_foot_geometry(self):
        # Exact boundary transforms, foot flight never lies on support.
        tr = FootTrack(G, [
            Phase(0, 8, "plant", G.heel, (100, 500), (100, 500), support="tile1"),
            Phase(8, 20, "swing", G.heel, (100, 500), (210, 480), lift=35),
            Phase(20, 30, "plant", G.heel, (210, 480), (210, 480), support="step2"),
        ], fps=24)
        self.assertEqual(tr.sample(8).mode, "swing")
        self.assertIsNone(tr.sample(14).support)
        self.assertAlmostEqual(tr.sample(14).heel[1], 455)
        self.assertEqual(tr.sample(20).mode, "plant")
        self.assertEqual(tr.sample(20).heel, (210, 480))
        self.assertEqual(tr.sample(20).support, "step2")
        self.assertEqual(tr.velocity(26, "ankle"), (0., 0.))
        for i in range(31):
            s = tr.sample(i)
            self.assertAlmostEqual(distance(s.ankle, s.heel), distance(G.ankle, G.heel))

    def test_out_of_order_samples_are_exact(self):
        tr = FootTrack(G, [Phase(0, 12, "swing", G.heel, (0, 0), (100, 0), 0, 15, lift=24)])
        ref = [tr.sample(f) for f in range(13)]
        order = list(range(13)); random.Random(9).shuffle(order)
        for f in order:
            self.assertEqual(tr.sample(f), ref[f])
        self.assertEqual(tr.velocity(0, "heel"), tuple((b-a)*24 for a,b in zip(ref[0].heel,ref[1].heel)))

    def test_rejects_drifting_support(self):
        with self.assertRaises(ValueError):
            FootTrack(G, [Phase(0, 10, "plant", G.heel, (0, 0), (3, 0), support="x")])

    def test_rejects_missing_support(self):
        with self.assertRaises(ValueError):
            FootTrack(G, [Phase(0, 10, "plant", G.heel, (0, 0), (0, 0))])

    def test_rejects_angle_change_in_plant(self):
        with self.assertRaises(ValueError):
            FootTrack(G, [Phase(0, 10, "plant", G.heel, (0,0),(0,0),0,10,support="x")])

    def test_rejects_teleport_at_boundary(self):
        with self.assertRaises(ValueError):
            FootTrack(G, [Phase(0, 10, "plant", G.heel, (0,0),(0,0),support="x"), Phase(10,20,"plant",G.heel,(1,0),(1,0),support="x")])

    def test_rejects_gap(self):
        with self.assertRaises(ValueError):
            FootTrack(G, [Phase(0, 10,"plant", G.heel,(0,0),(0,0),support="x"),Phase(11,20,"plant",G.heel,(0,0),(0,0),support="x")])

    def test_rejects_noninteger_frame(self):
        tr = FootTrack(G, [Phase(0, 10,"plant",G.heel,(0,0),(0,0),support="x")])
        with self.assertRaises((TypeError, ValueError)):
            tr.sample(2.5)

class PropTests(unittest.TestCase):
    def test_transform_clockwise_and_named_local_anchor(self):
        t = Transform((100, 200), 90, 2.0, (1, 1))
        v = t.point((11, 1))
        self.assertAlmostEqual(v[0],100)
        self.assertAlmostEqual(v[1],220)

    def test_shared_prop_bindings_receiver_giver_anchor_truth(self):
        prop = PropTrack([PropKey(0, (100, 200), 0, 1), PropKey(24,(240,180),45,1)],
                         {"left":(-15,0),"right":(15,0)}, fps=24)
        a = AnchorBinding(prop,"left",0,18)
        b = AnchorBinding(prop,"right",12,24)
        for i in range(12,19):
            self.assertAlmostEqual(distance(a.target(i),b.target(i)),30)
        self.assertIsNone(a.target(19))
        self.assertIsNone(b.target(11))
        self.assertIsNotNone(b.target(24))
        self.assertAlmostEqual(distance(a.target(16),prop.anchor(16,"left")),0)
        self.assertGreater(math.hypot(*prop.velocity(12,"right")),0)
        self.assertEqual(prop.sample(12),prop.sample(12))

    def test_missing_prop_anchor_fails_early(self):
        p=PropTrack([PropKey(0,(0,0),0,1)],{"left":(0,0)})
        with self.assertRaises(ValueError):
            AnchorBinding(p,"missing",0,1)

    def test_duplicate_keys_fail(self):
        with self.assertRaises(ValueError):
            PropTrack([PropKey(0,(0,0),0,1),PropKey(0,(1,0),0,1)],{})

class IKTests(unittest.TestCase):
    def test_two_link_preserves_lengths_and_branch(self):
        for sign in [-1,1]:
            q=solve_joint((100,100),(150,110),40,35,sign)
            self.assertAlmostEqual(distance(q,(100,100)),40)
            self.assertAlmostEqual(distance(q,(150,110)),35)
            cross=(50*(q[1]-100)-10*(q[0]-100))
            self.assertGreater(cross*sign,0)
    def test_unreachable_not_clamped(self):
        for end in [(0,0),(100,100),(70,0)]:
            with self.assertRaises(ValueError):
                solve_joint((0,0),end,40,30,1)

if __name__ == "__main__": unittest.main()
