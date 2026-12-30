import unittest
from queue_poses import expand

class TestExpressions(unittest.TestCase):
    def test_four_alias_reset(self):
        keys={k: {} for k in ('Happy','Happy__0','Happy__1','Happy__2','Sad','Sad__0')}
        a,b=expand({'keys':keys},[{'shape':{'Happy':.5}},{'shape':{'Sad':.2}}])
        self.assertEqual([a['shape'][k] for k in keys],[.5,.5,.5,.5,0,0])
        self.assertEqual([b['shape'][k] for k in keys],[0,0,0,0,.2,.2])
    def test_unsupported_alias(self):
        with self.assertRaises(KeyError): expand({'keys':{'Happy':{}}},[{'shape':{'Happy__1':.2}}])
    def test_invalid_weight(self):
        for x in (-.2,1.1,True,'0.2'):
            with self.assertRaises(ValueError):expand({'keys':{'Happy':{}}},[{'shape':{'Happy':x}}])
if __name__=='__main__': unittest.main()
