import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'dot'))
from view_keys import blend_path,view_path
class ViewKeyTests(unittest.TestCase):
 def test_authored_middle_key(self):
  self.assertEqual(view_path(('M0 0 Q10 20 30 40Z','M0 0 Q20 40 40 50Z','M0 0 Q40 60 60 70Z'),.5),'M0.000 0.000 Q20.000 40.000 40.000 50.000Z')
 def test_midpoints(self):
  self.assertEqual(blend_path('M-1 2 L4 5Z','M1 4 L8 9Z',.5),'M0.000 3.000 L6.000 7.000Z')
 def test_mismatched_command_rejected_even_same_number_count(self):
  with self.assertRaises(ValueError):blend_path('M0 0 L1 2','M0 0 Q1 2',.5)
 def test_invalid_parameter(self):
  with self.assertRaises(ValueError):view_path(('M0 0','M1 1','M2 2'),1.1)
  with self.assertRaises(ValueError):blend_path('M0 0','M1 1',float('nan'))
if __name__=='__main__':unittest.main()
