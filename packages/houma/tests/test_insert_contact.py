import sys, unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'dot'))
from insert_contact import cuff_position,draw_connected_forearm
class InsertContactTest(unittest.TestCase):
 def test_mirrored_cuff_rotates_about_contact(self):
  self.assertEqual(cuff_position((100,100),(-30,0)),(70,100))
  self.assertEqual(cuff_position((100,100),(-30,0),True),(130,100))
  x,y=cuff_position((100,100),(-30,0),False,90);self.assertAlmostEqual(x,100);self.assertAlmostEqual(y,70)
 def test_extension_connects_visible_edge_to_cuff_not_contact(self):
  im=Image.new('RGBA',(200,100));c=draw_connected_forearm(im,(100,50),50,(230,140,20,255))
  self.assertGreater(im.getpixel((0,50))[3],0);self.assertGreater(im.getpixel((round(c[0]),round(c[1])))[3],0)
  self.assertEqual(im.getpixel((100,50))[3],0)
