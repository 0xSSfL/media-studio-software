"""Recovered D31 native camera geometry regression (optional Pillow)."""
import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'animation_helpers'))
try:
    from PIL import Image, ImageDraw
    from resolution_selector import native_camera, native_box, output_size
except ImportError:
    Image=None

@unittest.skipIf(Image is None,'optional Pillow unavailable')
class TestNativeResolution(unittest.TestCase):
    def setUp(self):
        self.stage=Image.new('RGB',(2560,1440),(30,44,80))
        ImageDraw.Draw(self.stage).rectangle((900,420,1800,1200), fill=(255,170,15))
    def test_native_geometry_unchanged(self):
        original=self.stage.crop((360,200,2200,1240)).resize((1920,1080),Image.Resampling.LANCZOS).convert('RGB')
        self.assertEqual(native_box(self.stage,(180,100,1100,620),'1080p').tobytes(),original.tobytes())
        self.assertEqual(native_camera(self.stage,640,360,1,'1080p').size,(1920,1080))
        self.assertEqual(native_camera(self.stage,640,360,1,'720p').size,(1280,720))
    def test_no_720p_frame_as_native_1080p(self):
        stage=Image.new('RGB',(1280,720))
        with self.assertRaises(ValueError):native_camera(stage,640,360,1,'1080p')
        with self.assertRaises(ValueError):native_box(stage,(0,0,1280,720),'1080p')
        self.assertEqual(native_camera(stage,640,360,1,'720p').size,(1280,720))
    def test_invalid_stage_and_camera_fail_explicitly(self):
        for size in [(2500,1440),(2560,720),(0,0)]:
            with self.assertRaises(ValueError):native_camera(Image.new('RGB',size),640,360,1,'1080p')
        for zoom in [0,-1,1e-100,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):native_camera(self.stage,640,360,zoom,'1080p')
        with self.assertRaises(ValueError):native_box(self.stage,(10,20,10,30),'1080p')
        with self.assertRaises(ValueError):native_box(self.stage,(-1e30,0,1280,720),'1080p')
        with self.assertRaises(ValueError):output_size('4k')
