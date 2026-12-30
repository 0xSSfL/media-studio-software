import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
PKG=Path(__file__).resolve().parent.parent
HAS_FFMPEG=bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
try:
    import numpy
    HAS_NUMPY=True
except ImportError:
    HAS_NUMPY=False

@unittest.skipUnless(HAS_FFMPEG and HAS_NUMPY,"ffmpeg and optional numpy required")
class TestRegionsEntrypoint(unittest.TestCase):
    def test_opt_in_temporal_regions_only_does_not_claim_full_qa(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            clip=base/"clip.mp4"
            subprocess.run(["ffmpeg","-v","error","-threads","1","-f","lavfi","-i","color=black:s=160x120:r=10:d=1","-c:v","libx264","-threads","1","-y",str(clip)],check=True)
            conf=base/"regions.json"
            conf.write_text(json.dumps({"schema_version":1,"cuts_seconds":[],"regions":[{"id":"test","roi":[0,0,96,96],"frame_range":[0,10],"downsample":2,"block_size":8,"search_radius":2}]}))
            result=subprocess.run([sys.executable,str(PKG/"qa_runner.py"),str(clip),"--regions-only","--temporal-regions",str(conf)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            rep=json.loads(result.stdout)
            self.assertEqual(rep["review_scope"],"regional_diagnostics_only")
            self.assertIn("temporal_regions",rep)
            self.assertEqual(rep["temporal_regions"]["status"],"complete")
            self.assertNotIn("motion",rep)
            self.assertNotIn("loudnorm",rep)
            self.assertNotIn("artistic_pass",rep)
            self.assertIsNone(rep["probe"]["video"]["nb_read_frames"],"regions-only must not force a full legacy frame count")
    def test_regions_only_requires_an_explicit_config(self):
        result=subprocess.run([sys.executable,str(PKG/"qa_runner.py"),"does-not-exist.mp4","--regions-only"],capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
        self.assertIn("requires",result.stderr)
    def test_malformed_config_is_rejected_before_media_read(self):
        with tempfile.TemporaryDirectory() as td:
            config=Path(td)/"bad.json"
            config.write_text('{"regions": [')
            result=subprocess.run([sys.executable,str(PKG/"qa_runner.py"),"does-not-exist.mp4","--temporal-regions",str(config)],capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertIn("config",result.stderr.lower())
    def test_regional_options_require_explicit_bounded_mode(self):
        with tempfile.TemporaryDirectory() as td:
            conf=Path(td)/"regions.json"
            conf.write_text(json.dumps({"regions":[]}))
            r=subprocess.run([sys.executable,str(PKG/"qa_runner.py"),"does-not-exist.mp4","--temporal-regions",str(conf)],capture_output=True,text=True)
            self.assertEqual(r.returncode,2)
            self.assertIn("requires --regions-only",r.stderr)
    def test_regions_only_rejects_baseline_before_opening_it(self):
        r=subprocess.run([sys.executable,str(PKG/"qa_runner.py"),"does-not-exist.mp4","--regions-only","--temporal-regions","config.json","--baseline","malicious.m3u8"],capture_output=True,text=True)
        self.assertEqual(r.returncode,2)
        self.assertIn("does not support --baseline",r.stderr)
