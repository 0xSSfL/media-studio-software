import unittest
from score_benchmark import score
class T(unittest.TestCase):
 def test_hit_miss_fp(self):
  r=score({'candidates':[{'id':'a','start':10,'end':40,'rank':1,'selected':True},
   {'id':'b','start':100,'end':120,'rank':2,'selected':True},
   {'id':'c','start':200,'end':220,'rank':3,'selected':False}],
   'reference':[{'id':'r1','start':12,'end':38},{'id':'r2','start':300,'end':330}],
   'random_windows':[{'start':0,'end':30,'gem':False},{'start':500,'end':530,'gem':True}],
   'cpu_seconds':12.5})
  self.assertEqual(r['false_positives'],['b']);self.assertEqual(r['missed_gems'],['r2'])
  self.assertEqual(r['recall'],0.5);self.assertEqual(r['random_gem_rate'],0.5)
  self.assertEqual(r['hits'][0]['start_err_s'],-2)
 def test_empty_reference_no_invented_recall(self):
  self.assertIsNone(score({'candidates':[],'reference':[]})['recall'])
if __name__=='__main__': unittest.main()
