"""Small regression tests for V7.1 reusable acting and painted cloud helpers."""
import unittest
import sys
from pathlib import Path

# Keep stdlib-only core test runs working. Cloud paint requires the optional
# image dependencies; in real image-enabled environments this test must run.
HELPERS = Path(__file__).resolve().parent.parent / "animation_helpers"
sys.path.insert(0, str(HELPERS))
try:
 import numpy as np
 from PIL import Image,ImageDraw,ImageFilter
except ImportError:
 Image = None
from acting_beats import ease,anticipation,damped_settle,delayed_followthrough
if Image is not None:
 from cloud_skin import paint_cloud
class TestHelpers(unittest.TestCase):
 def test_ease_and_anticipation(self):
  self.assertEqual(ease(0,1,2),0);self.assertEqual(ease(3,1,2),1);self.assertEqual(ease(1.5,1,2),.5)
  self.assertEqual(anticipation(0,1,2,3,4),0);self.assertEqual(anticipation(2.5,1,2,3,4),1);self.assertEqual(anticipation(4,1,2,3,4),0)
 def test_damped_and_delayed(self):
  self.assertEqual(damped_settle(0),1);self.assertEqual(damped_settle(-1),0);self.assertEqual(damped_settle(9),0);self.assertEqual(delayed_followthrough(1),damped_settle(0));self.assertEqual(delayed_followthrough(8),0)
  self.assertTrue(all(abs(damped_settle(i))<=.72**i+1e-9 for i in range(9)))
 @unittest.skipIf(Image is None, "optional Pillow/NumPy image dependencies unavailable")
 def test_default_alpha_and_determinism(self):
  tile=Image.new('RGBA',(240,90));d=ImageDraw.Draw(tile);d.ellipse((8,8,220,80),fill=(226,239,240,240));tile=tile.filter(ImageFilter.GaussianBlur(4))
  for kind in ('thick','thin','upper','lower'):
   a=paint_cloud(tile,kind);b=paint_cloud(tile,kind);self.assertEqual(a.size,tile.size);self.assertEqual(a.tobytes(),b.tobytes());self.assertEqual(a.getchannel('A').tobytes(),tile.getchannel('A').tobytes());self.assertNotEqual(a.convert('RGB').tobytes(),tile.convert('RGB').tobytes())
if __name__=='__main__':unittest.main()
