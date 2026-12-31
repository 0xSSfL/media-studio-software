"""Tests for opt-in temporal region diagnostics. Real FFmpeg clips, no model."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from pathlib import Path

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))
try:
    import numpy as np
except ImportError:
    np = None
import temporal_regions
from temporal_regions import analyze_video

FF = bool(shutil.which("ffmpeg") and shutil.which("ffprobe") and np is not None)


def config(**region):
    return {"schema_version": 1, "regions": [dict(id="actor", roi=[8, 8, 80, 64],
             downsample=1, block_size=16, search_radius=4, **region)]}


def write_clip(root, frames, name="clip.mkv", fps=10):
    path = root / name
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "2",
        "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "96x80",
        "-framerate", str(fps), "-i", "-", "-c:v", "ffv1", "-pix_fmt", "bgr0",
        str(path)], input=np.stack(frames).tobytes(), check=True)
    return path


def score_rows(result):
    return result["regions"][0]["transitions"]


@unittest.skipUnless(FF, "FFmpeg/ffprobe and NumPy required")
class TemporalRegionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        rng = np.random.default_rng(3)
        pattern = rng.integers(60, 240, (16, 16, 3), dtype=np.uint8)
        frames = [np.zeros((80,96,3), dtype=np.uint8) for _ in range(8)]
        frames[0][24:40,24:40] = pattern
        frames[1][24:40,26:42] = pattern
        # f2 pattern disappears entirely: motion vector alone cannot explain.
        frames[3][12:52,16:80] = (100,150,180)
        frames[4][12:52,16:80] = (100,150,180)
        frames[5][12:52,16:80] = (100,150,180)
        cls.clip = write_clip(cls.root, frames)
        eyes = []
        for n in range(8):
            f = np.full((80,96,3), [170,120,80], np.uint8)
            if n not in (5,):
                f[20:26,18:28] = (249,241,218)
            if n in (0,1,3,4,6,7):
                f[21:27,58:68] = (250,241,218)
            eyes.append(f)
        cls.eye = write_clip(cls.root, eyes, "eyes.mkv")
        # True VFR from lossless PPM frames. ffconcat quantizes timings to its
        # input time base; assertions compare actual ffprobe PTS, not intent.
        for i in range(4):
            (cls.root/f"v{i}.ppm").write_bytes(b"P6\n96 80\n255\n"+frames[i].tobytes())
        (cls.root/"v.ffconcat").write_text("ffconcat version 1.0\nfile v0.ppm\nduration 0.12\nfile v1.ppm\nduration 0.28\nfile v2.ppm\nduration 0.08\nfile v3.ppm\nduration 0.20\nfile v3.ppm\n")
        cls.vfr = cls.root/"vfr.mkv"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-threads","2","-f","concat","-safe","1","-i",str(cls.root/"v.ffconcat"),
                        "-fps_mode","vfr","-c:v","ffv1","-pix_fmt","bgr0",str(cls.vfr)],check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_all_frames_verified_and_disappearance_prioritized_by_residual(self):
        result = analyze_video(self.clip, config())
        self.assertEqual("complete", result["status"], result)
        self.assertEqual(8, result["coverage"]["decoded_frames"])
        self.assertEqual(8, result["coverage"]["probed_frames"])
        self.assertEqual(7, len(score_rows(result)))
        first, second = score_rows(result)[:2]
        self.assertEqual((0, 1), (first["previous_frame"], first["frame"]))
        # Native coordinates and exact known 2px translation for one block.
        self.assertGreaterEqual(first["displacement_max_px"], 2)
        self.assertGreater(second["residual_p90"], first["residual_p90"])
        self.assertEqual(0, second["displacement_max_px"])
        self.assertIn("limitations", result)
        self.assertNotIn("artistic_score", result)
        json.dumps(result, allow_nan=False)

    def test_true_vfr_pts_follow_probe_not_nominal_fps(self):
        observed = json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames",
                  "-show_entries","frame=best_effort_timestamp_time","-of","json",str(self.vfr)]))
        pts = [float(f["best_effort_timestamp_time"]) for f in observed["frames"]]
        self.assertGreater(len({round(b-a, 2) for a,b in zip(pts,pts[1:])}), 1)
        report = analyze_video(self.vfr, config())
        self.assertEqual("complete", report["status"], report)
        self.assertEqual(pts[1:], [r["time_s"] for r in score_rows(report)])
        self.assertEqual(pts[:-1], [r["previous_time_s"] for r in score_rows(report)])

    def test_cut_crossing_excluded_not_ranked(self):
        conf = config(frame_range=[1,6])
        conf["cuts_seconds"] = [.25]
        report = analyze_video(self.clip, conf)
        self.assertEqual("complete", report["status"], report)
        self.assertEqual([2,4,5], [r["frame"] for r in score_rows(report)])
        self.assertEqual(1, report["regions"][0]["cut_skips"])
        self.assertEqual(5, report["regions"][0]["frames_in_window"])

    def test_half_open_time_window(self):
        report=analyze_video(self.clip, config(time_range=[.2,.6]))
        self.assertEqual("complete",report["status"],report)
        self.assertEqual([3,4,5],[r["frame"] for r in score_rows(report)])
        self.assertEqual(4,report["regions"][0]["frames_in_window"])

    def test_marked_blink_is_retained_not_suppressed(self):
        report=analyze_video(self.eye, config(area={"rgb_min":[225,220,186], "max_red_minus_blue":55,
                       "min_component_area":40,"min_separation_x":30,"max_separation_y":22},
                       expected_events=[{"frame_range":[5,7],"label":"intended blink"}]))
        self.assertEqual("complete",report["status"],report)
        events=report["regions"][0]["area_events"]
        self.assertEqual([2,3,5,6],[e["frame"] for e in events],events)
        self.assertEqual([[],[],["intended blink"],["intended blink"]],[e["expected_labels"] for e in events])
        self.assertEqual((60,0),(events[0]["previous_far_area_px"],events[0]["far_area_px"]))

    def test_cut_prevents_area_event(self):
        conf=config(area={"rgb_min":[225,220,186], "max_red_minus_blue":55,
                        "min_component_area":40,"min_separation_x":30,"max_separation_y":22})
        conf["cuts_seconds"]=[.2]
        report=analyze_video(self.eye, conf)
        self.assertEqual("complete",report["status"],report)
        self.assertEqual([3,5,6],[e["frame"] for e in report["regions"][0]["area_events"]])

    def test_frame_range_beyond_available_media_is_error(self):
        result=analyze_video(self.clip, config(frame_range=[0,9]))
        self.assertEqual("error",result["status"])
        self.assertEqual([],result["regions"])
        self.assertIn("coverage",result["error"].lower())

    def test_time_range_beyond_available_media_is_error(self):
        result=analyze_video(self.clip, config(time_range=[0,3.0]))
        self.assertEqual("error",result["status"])
        self.assertEqual([],result["regions"])
        self.assertIn("coverage",result["error"].lower())

    def test_roi_outside_image_rejected(self):
        c=config();c["regions"][0]["roi"]=[70,70,40,20]
        result=analyze_video(self.clip,c)
        self.assertEqual("error",result["status"])
        self.assertEqual([],result["regions"])
        self.assertIn("roi",result["error"].lower())

    def test_incomplete_decoder_fails_even_if_decoder_exits_zero(self):
        fake=self.root/"short_decode"
        fake.write_text("#!"+sys.executable+"\nimport sys\nsys.stdout.buffer.write(bytes(96*80*3))\n")
        fake.chmod(0o700)
        result=analyze_video(self.clip,config(),ffmpeg=str(fake))
        self.assertEqual("error",result["status"])
        self.assertEqual([],result["regions"])
        self.assertIn("coverage",result["error"].lower())

    def test_invalid_ffprobe_timestamp_is_error(self):
        fake=self.root/"bad_probe"
        fake.write_text("#!"+sys.executable+"\nimport sys,subprocess\nif '-show_frames' in sys.argv:\n print('best_effort_timestamp_time=N/A|width=96|height=80')\nelse:\n sys.exit(subprocess.call(["+repr(shutil.which('ffprobe'))+",*sys.argv[1:]]))\n")
        fake.chmod(0o700)
        result=analyze_video(self.clip,config(),ffprobe=str(fake))
        self.assertEqual("error",result["status"])
        self.assertIn("timestamp",result["error"].lower())
        self.assertEqual([],result["regions"])

    def test_inconsistent_geometry_is_error(self):
        fake=self.root/"bad_dimensions"
        fake.write_text("#!"+sys.executable+"\nimport sys,subprocess\nif '-show_frames' in sys.argv:\n print('best_effort_timestamp_time=0|width=95|height=80')\nelse:\n sys.exit(subprocess.call(["+repr(shutil.which('ffprobe'))+",*sys.argv[1:]]))\n")
        fake.chmod(0o700)
        result=analyze_video(self.clip,config(),ffprobe=str(fake))
        self.assertEqual("error",result["status"])
        self.assertIn("dimensions",result["error"].lower())

    def test_no_comparable_pairs_not_false_success(self):
        conf=config(frame_range=[0,2])
        conf["cuts_seconds"]=[.1]
        result=analyze_video(self.clip,conf)
        self.assertEqual("error",result["status"])
        self.assertIn("comparable",result["error"].lower())

    def test_invalid_config_unknown_key(self):
        conf=config();conf["another_key"]=True
        result=analyze_video(self.clip,conf)
        self.assertEqual("error",result["status"])
        self.assertIn("unknown",result["error"].lower())

    def test_duplicate_region_ids_rejected(self):
        conf=config();conf["regions"].append(conf["regions"][0].copy())
        result=analyze_video(self.clip,conf)
        self.assertEqual("error",result["status"])
        self.assertIn("duplicate",result["error"].lower())

    def test_invalid_numeric_bool_rejected(self):
        conf=config();conf["regions"][0]["downsample"]=True
        result=analyze_video(self.clip,conf)
        self.assertEqual("error",result["status"])
        self.assertIn("downsample",result["error"].lower())

    def test_conflicting_time_and_frame_windows_rejected(self):
        result=analyze_video(self.clip,config(frame_range=[0,2],time_range=[0,.2]))
        self.assertEqual("error",result["status"])
        self.assertIn("window",result["error"].lower())


    def test_excessive_feature_components_fail_closed(self):
        f=np.full((80,96,3),[170,120,80],np.uint8)
        # 324 isolated white one-pixel components in the ROI: not two eyes.
        f[12:48:2,12:48:2]=(255,255,230)
        clip=write_clip(self.root,[f,f],"busy-area.mkv")
        report=analyze_video(clip,config(area={"rgb_min":[225,220,186],
                   "max_red_minus_blue":55,"min_component_area":1,
                   "min_separation_x":30,"max_separation_y":22}))
        self.assertEqual("error",report["status"],report)
        self.assertIn("components",report["error"].lower())
        self.assertEqual([],report["regions"])

    def test_decoder_with_extra_bytes_is_error(self):
        fake=self.root/"extra_decode"
        fake.write_text("#!"+sys.executable+"\nimport sys\nsys.stdout.buffer.write(bytes(96*80*3*8+1))\n")
        fake.chmod(0o700)
        report=analyze_video(self.clip,config(),ffmpeg=str(fake))
        self.assertEqual("error",report["status"])
        self.assertIn("coverage",report["error"].lower())
        self.assertEqual([],report["regions"])


    def test_stalled_timestamp_probe_times_out_and_reaps(self):
        pidfile=self.root/"probe-pid"
        fake=self.root/"stall_probe"
        fake.write_text("#!"+sys.executable+"\nimport os,sys,time,subprocess,pathlib\nif '-show_frames' in sys.argv:\n pathlib.Path("+repr(str(pidfile))+").write_text(str(os.getpid())+chr(32)+str(time.monotonic()))\n print('best_effort_timestamp_time=0|width=96|height=80',flush=True)\n time.sleep(8.0)\nelse:\n sys.exit(subprocess.call(["+repr(shutil.which("ffprobe"))+",*sys.argv[1:]]))\n")
        fake.chmod(0o700)
        with patch.object(temporal_regions,"_PROBE_DEADLINE_SECONDS",.6,create=True):
            report=analyze_video(self.clip,config(),ffprobe=str(fake))
        self.assertEqual("error",report["status"])
        self.assertIn("timed out",report["error"].lower())
        self.assertEqual([],report["regions"])
        pid, child_started = pidfile.read_text().split()
        self.assertLess(time.monotonic()-float(child_started),3.0)
        with self.assertRaises(ProcessLookupError):
            os.kill(int(pid),0)

    def test_stalled_raw_decode_read_times_out_and_reaps(self):
        pidfile=self.root/"decode-read-pid"
        fake=self.root/"stall_decode_read"
        fake.write_text("#!"+sys.executable+"\nimport os,sys,time,pathlib\npathlib.Path("+repr(str(pidfile))+").write_text(str(os.getpid())+chr(32)+str(time.monotonic()))\nsys.stdout.buffer.write(bytes(96*80*3//2));sys.stdout.flush()\ntime.sleep(8.0)\n")
        fake.chmod(0o700)
        with patch.object(temporal_regions,"_DECODE_DEADLINE_SECONDS",.6,create=True):
            report=analyze_video(self.clip,config(),ffmpeg=str(fake))
        self.assertEqual("error",report["status"])
        self.assertIn("timed out",report["error"].lower())
        self.assertEqual([],report["regions"])
        pid, child_started = pidfile.read_text().split()
        # Bound the actual stalled child, excluding unrelated probe/setup
        # overhead. Timeout status and reaping remain mandatory.
        self.assertLess(time.monotonic()-float(child_started),3.0)
        with self.assertRaises(ProcessLookupError):
            os.kill(int(pid),0)

    def test_stalled_decode_wait_after_eof_times_out_and_reaps(self):
        pidfile=self.root/"decode-wait-pid"
        fake=self.root/"stall_decode_wait"
        fake.write_text("#!"+sys.executable+"\nimport os,sys,time,pathlib\npathlib.Path("+repr(str(pidfile))+").write_text(str(os.getpid())+chr(32)+str(time.monotonic()))\nsys.stdout.buffer.write(bytes(96*80*3*8));sys.stdout.flush();os.close(1)\ntime.sleep(8.0)\n")
        fake.chmod(0o700)
        with patch.object(temporal_regions,"_DECODE_DEADLINE_SECONDS",.6,create=True):
            report=analyze_video(self.clip,config(),ffmpeg=str(fake))
        self.assertEqual("error",report["status"])
        self.assertIn("timed out",report["error"].lower())
        self.assertEqual([],report["regions"])
        pid, child_started = pidfile.read_text().split()
        self.assertLess(time.monotonic()-float(child_started),3.0)
        with self.assertRaises(ProcessLookupError):
            os.kill(int(pid),0)

    def test_reject_url_without_input_fetch(self):
        result=analyze_video("https://example.invalid/clip.mp4",config(),ffprobe="nonexistent")
        self.assertEqual("error",result["status"])
        self.assertIn("local",result["error"].lower())

if __name__=="__main__":
    unittest.main()
