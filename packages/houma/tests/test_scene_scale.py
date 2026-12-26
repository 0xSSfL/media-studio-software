"""Scale gate depends on actual source camera, not screen heuristics."""
import unittest,tempfile,os,json,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parents[1]/'dot'))
from scene_scale import check_actor_scale
from cafe_projection import project
class SceneScaleTests(unittest.TestCase):
 def test_scene_metric_recovery_and_pass(self):
  # Synthetic calibrated camera: ground mapping invertible; known image y
  # increases with depth and decreases with height, no assumed door pixels.
  P=[[1,0,0,0],[0,1,-1,2],[0,1,.1,5]]
  with tempfile.TemporaryDirectory() as d:
   path=Path(d)/'stage.json';path.write_text(json.dumps({'s':{'P':P}}))
   with patch.dict(os.environ,{'HOUMA_STAGE_JSON':str(path)}):
    u,v=project('s',(1,2,0));_,top=project('s',(1,2,1.3));_,big=project('s',(1,2,3.0))
    okay=check_actor_scale('s',(u*1920,v*1080),top*1080,(1920,1080),1.3)
    giant=check_actor_scale('s',(u*1920,v*1080),big*1080,(1920,1080),1.3)
    self.assertTrue(okay.passed);self.assertAlmostEqual(okay.measured_height_m,1.3)
    self.assertFalse(giant.passed);self.assertAlmostEqual(giant.measured_height_m,3.0);self.assertLess(giant.recommended_scale,0.5)
 def test_invalid_parameters(self):
  with self.assertRaises(ValueError):check_actor_scale('s',(10,10),20,(1920,1080),1.3)
  with self.assertRaises(ValueError):check_actor_scale('s',(10,10),0,(1920,0),1.3)
  with self.assertRaises(ValueError):check_actor_scale('s',(10,10),0,(1920,1080),0)
if __name__=='__main__':unittest.main()
