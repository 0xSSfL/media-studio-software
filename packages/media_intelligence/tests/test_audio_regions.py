"""Opt-in audio QA tests. Actual fixtures are generated locally in temporary directories."""
import hashlib,json,math,os,shutil,subprocess,sys,tempfile,unittest,wave
from pathlib import Path
import importlib.util
try:
    import numpy as np
except ImportError:
    np=None

PKG=Path(__file__).resolve().parent.parent
if not (PKG/'audio_regions.py').exists():
    PKG=Path(os.environ.get('AUDIO_REGIONS_MODULE_DIR', PKG.parent))
_spec=importlib.util.spec_from_file_location('audio_regions',PKG/'audio_regions.py')
ar=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ar)

def write_wav(path,x,sr=16000):
    with wave.open(str(path),'wb') as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes(np.asarray(np.clip(x,-.999,.999)*32767,dtype='<i2').tobytes())

@unittest.skipUnless(np is not None and shutil.which('ffmpeg') and shutil.which('ffprobe'),'optional NumPy and local FFmpeg required')
class TestAudioRegions(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.dir=Path(self.tmp.name)
        rng=np.random.default_rng(42)
        self.raw=rng.normal(0,.11,16000)
        self.raw*=np.sin(np.pi*np.arange(16000)/16000)
        self.ref=self.dir/'ref.wav';write_wav(self.ref,self.raw)
        self.mix=self.dir/'mix.wav'
        self.wrong=self.dir/'wrong.wav';write_wav(self.wrong,rng.normal(0,.08,16000))
        self.config={'references':[{'id':'line','path':'ref.wav','sha256':hashlib.sha256(self.ref.read_bytes()).hexdigest(),'start_s':1.0,'search_s':.4}]}
    def tearDown(self):self.tmp.cleanup()
    def res(self):return ar.analyze_audio(self.mix,self.config)
    def test_six_frame_late_and_wrong_clip(self):
        mix=np.zeros(16000*3);mix[20000:36000]=self.raw
        write_wav(self.mix,mix)
        d=self.res();r=d['references'][0]
        self.assertEqual(d['source_sha256'],hashlib.sha256(self.mix.read_bytes()).hexdigest());self.assertEqual(r['status'],'MATCHED');self.assertAlmostEqual(r['offset_s'],.25,places=3);self.assertGreater(r['ncc'],.98)
        self.config['references'][0].update(path='wrong.wav',sha256=hashlib.sha256(self.wrong.read_bytes()).hexdigest())
        r=self.res()['references'][0]
        self.assertEqual(r['status'],'UNCERTAIN_LOW_CORRELATION');self.assertIsNone(r['offset_s'])
    def test_missing_hash_mismatch_and_silence_are_not_sync_fail(self):
        write_wav(self.mix,np.zeros(48000))
        self.assertEqual(self.res()['references'][0]['status'],'UNCERTAIN_LOW_CORRELATION')
        self.config['references'][0]['sha256']='0'*64
        self.assertEqual(self.res()['references'][0]['status'],'REFERENCE_HASH_MISMATCH')
        self.ref.unlink()
        self.assertEqual(self.res()['references'][0]['status'],'MISSING_REFERENCE')
    def test_bounds_validation_and_unsafe_refs(self):
        write_wav(self.mix,np.zeros(48000))
        for bad in ('https://example.invalid/a.wav','/etc/passwd','../elsewhere.wav','file:ref.wav','a\\b.wav'):
            with self.subTest(bad=bad):
                self.config['references'][0]['path']=bad
                with self.assertRaises(ValueError):self.res()
        self.config['references'][0]['path']='ref.wav';self.config['references'][0]['start_s']=float('nan')
        with self.assertRaises(ValueError):self.res()
    def test_external_symlink_rejected(self):
        write_wav(self.mix,np.zeros(48000))
        with tempfile.TemporaryDirectory() as d:
            outside=Path(d)/'outside.wav';write_wav(outside,self.raw)
            (self.dir/'escape.wav').symlink_to(outside)
            self.config['references'][0]['path']='escape.wav'
            with self.assertRaises(ValueError):self.res()
    def test_missing_audio_stream(self):
        src=self.dir/'video.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=64x64:r=24:d=1','-an','-c:v','libx264','-threads','1',str(src)],check=True)
        result=ar.analyze_audio(src,self.config)
        self.assertEqual(result['audio_status'],'NO_AUDIO')
        self.assertIsNone(result['references'][0]['offset_s'])
    def test_gap_is_not_a_continuous_timeline(self):
        write_wav(self.mix,np.r_[self.raw,self.raw,self.raw])
        dst=self.dir/'gap.mkv'
        subprocess.run(['ffmpeg','-v','error','-i',str(self.mix),'-af',r'asetpts=PTS+gte(T\,0.75)*0.2/TB','-c:a','pcm_s16le',str(dst)],check=True)
        r=ar.analyze_audio(dst,self.config)
        self.assertEqual(r['audio_status'],'UNSUPPORTED_TIMELINE')
        self.assertIsNone(r['references'][0]['offset_s'])
    def test_config_rejects_additional_unsafe_or_excess_fields(self):
        write_wav(self.mix,np.zeros(48000))
        self.config['input_uri']='https://example.invalid'
        with self.assertRaises(ValueError):self.res()
    def test_ambiguous_repeated_take_no_offset(self):
        mix=np.zeros(48000);mix[10000:26000]=self.raw;mix[26000:42000]=self.raw
        write_wav(self.mix,mix)
        self.config['references'][0].update(start_s=1.125,search_s=.75)
        r=self.res()['references'][0]
        self.assertEqual(r['status'],'UNCERTAIN_AMBIGUOUS_CORRELATION');self.assertIsNone(r['offset_s'])
    def test_mouth_fixed_roi_and_shift(self):
        # create 48 native frames at 24fps and amplitude-linked dark aperture
        sr=48000;frames=48; rng=np.random.default_rng(12)
        level=rng.uniform(.02,.22,frames)
        data=np.zeros((frames,64,64),dtype=np.uint8)+220
        for i,a in enumerate(level):data[i,20:20+int(4+a*90),24:40]=20
        wav=self.dir/'mouth.wav';write_wav(wav,np.concatenate([a*np.sin(2*np.pi*330*np.arange(2000)/sr) for a in level]),sr)
        raw=self.dir/'gray.raw';raw.write_bytes(data.tobytes())
        vid=self.dir/'mouth.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pixel_format','gray','-video_size','64x64','-framerate','24','-i',str(raw),'-i',str(wav),'-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-threads','1',str(vid)],check=True)
        cfg={'mouth_regions':[{'id':'speaker','start_s':0,'end_s':2,'width':64,'height':64,'fps':'24/1','roi':[22,18,20,26],'luma_threshold':110,'max_lag_frames':6}]}
        r=ar.analyze_audio(vid,cfg)['mouth_regions'][0]
        self.assertEqual(r['status'],'MEASURED_COARSE_ONLY');self.assertEqual(r['best_audio_lag_frames'],0);self.assertGreater(r['correlation'],.9)
        cfg['mouth_regions'][0]['roi']=[0,0,8,8]
        self.assertEqual(ar.analyze_audio(vid,cfg)['mouth_regions'][0]['status'],'UNDEFINED_STATIC_OR_SILENT')
        cfg['mouth_regions'][0]['roi']=[22,18,20,26]
        cfg['mouth_regions'][0]['end_s']=1.99
        self.assertEqual(ar.analyze_audio(vid,cfg)['mouth_regions'][0]['status'],'UNSUPPORTED_TIMELINE')
        cfg['mouth_regions'][0]['end_s']=2
        cfg['mouth_regions'][0]['width']=65
        self.assertEqual(ar.analyze_audio(vid,cfg)['mouth_regions'][0]['status'],'UNSUPPORTED_GEOMETRY')
        cfg['mouth_regions'][0]['width']=64
        cfg['mouth_regions'][0]['max_lag_frames']=10
        # The audio alone is six frames later; native video is unchanged.
        delayed=self.dir/'delayed.wav'
        moved=np.r_[np.zeros(6),level[:-6]]
        write_wav(delayed,np.concatenate([a*np.sin(2*np.pi*330*np.arange(2000)/sr) for a in moved]),sr)
        vid2=self.dir/'mouth_shifted.mp4'
        subprocess.run(['ffmpeg','-v','error','-i',str(vid),'-i',str(delayed),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-threads','1',str(vid2)],check=True)
        r=ar.analyze_audio(vid2,cfg)['mouth_regions'][0]
        self.assertEqual(r['status'],'MEASURED_COARSE_ONLY');self.assertEqual(r['best_audio_lag_frames'],6)
        self.assertGreater(r['correlation'],.9)

    def test_mouth_near_tie_requires_uncertainty(self):
        from unittest.mock import patch
        self.assertFalse(ar._clear_mouth_peak([{'audio_lag_frames':0,'correlation':.88},{'audio_lag_frames':-1,'correlation':.87}],6))
        self.assertTrue(ar._clear_mouth_peak([{'audio_lag_frames':0,'correlation':.88},{'audio_lag_frames':-1,'correlation':.70}],6))
        self.assertFalse(ar._clear_mouth_peak([{'audio_lag_frames':6,'correlation':.99}],6))
        with self.assertRaises(ValueError):
            ar._number(10**1000,'oversized',0,15)

    def test_numpy_absence_explicit_status(self):
        from unittest.mock import patch
        write_wav(self.mix,np.zeros(48000))
        with patch.object(ar,'np',None):
            r=self.res()
        self.assertEqual(r['audio_status'],'UNAVAILABLE_NUMPY')
        self.assertFalse(r['native_audio_perception'])
        self.assertIsNone(r['references'][0]['offset_s'])

if __name__=='__main__':unittest.main()
