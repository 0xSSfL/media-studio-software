"""Regression fixtures for delivery-stream identity, actual audio coverage and declared silence."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
import quality_gate as q

class TestTimingRules(unittest.TestCase):
    def metrics(self, duration=1200.0):
        return {"path":"fixture","width":1920,"height":1080,"fps":60.0,
                "codec":"h264","duration":duration,"start_time":0.0,
                "bitrate":10_000_000,"has_audio":True,"audio_stream_count":1,
                "video_stream_count":1,"audio":{"codec":"aac","sample_rate":48000,"duration":duration,"start_time":0.0}}

    def evaluate(self, out, audio=None, **kwargs):
        good = {"decode_ok":True,"decode_errors":[],"integrated_lufs":-16.0,
                "true_peak_db":-2.0,"error":None,"loudness_note":None,
                "audio_timeline":{"first_pts_s":0.0,"end_pts_s":out["duration"],"sample_rate_hz":48000,"continuous":True}}
        with patch.object(q,"probe_media",side_effect=[self.metrics(),out]), patch.object(q,"decode_and_measure_audio",return_value=audio or good):
            return q.evaluate_files("source","output",**kwargs)

    def test_nonfinite_intent_fails_before_probe(self):
        for kwargs in ({"expected_duration":float("nan")},{"loudness_tolerance":float("inf")},
                       {"true_peak_max":float("inf")},{"target_lufs":float("nan")},
                       {"native_height":0},{"crop_width":-1},{"decode_timeout":float("inf")}):
            with patch.object(q,"probe_media") as probe:
                result=q.evaluate_files("source","output",**kwargs)
                self.assertFalse(result["pass"],kwargs)
                probe.assert_not_called()

    def test_long_master_19_second_audio_truncation_fails(self):
        out = self.metrics(); out["audio"]["duration"]-=19
        result=self.evaluate(out)
        self.assertFalse(result["pass"],result)
        self.assertTrue(any("duration" in i or "end" in i for i in result["issues"]))

    def test_small_encoder_padding_is_tolerated(self):
        out=self.metrics(); out["audio"]["duration"]+=.037
        self.assertTrue(self.evaluate(out)["pass"])

    def test_expected_master_duration_is_not_percentage_tolerance(self):
        result=self.evaluate(self.metrics(1181),expected_duration=1200)
        self.assertFalse(result["pass"],result)

    def test_declared_silent_does_not_bypass_peak_or_loudness_for_audio_stream(self):
        out=self.metrics()
        measurement={"decode_ok":True,"decode_errors":[],"integrated_lufs":-4.0,"true_peak_db":0.0,
                     "error":None,"loudness_note":None,
                     "audio_timeline":{"first_pts_s":0.0,"end_pts_s":1200.0,"sample_rate_hz":48000,"continuous":True}}
        result=self.evaluate(out,audio=measurement,allow_silent=True)
        self.assertFalse(result["pass"],result)
        self.assertTrue(any("loudness" in i or "peak" in i for i in result["issues"]))

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class TestActualAudioCoverage(unittest.TestCase):
    def render(self,d, name, args):
        path=Path(d)/name
        cmd=["ffmpeg","-nostdin","-v","error","-y","-f","lavfi","-i",
             "testsrc2=size=320x180:rate=24:duration=3",*args,
             "-c:v","libx264","-crf","12","-preset","ultrafast","-c:a","aac",str(path)]
        try:
            subprocess.run(cmd,check=True,capture_output=True,timeout=60)
        except subprocess.CalledProcessError as e:
            if b"Unknown encoder 'libx264'" in e.stderr:
                self.skipTest("FFmpeg libx264 required")
            raise
        return path

    def test_default_audio_cannot_be_measured_against_different_stream(self):
        with tempfile.TemporaryDirectory() as d:
            media=self.render(d,"multiple.mp4",["-f","lavfi","-i","anullsrc=r=48000:cl=mono:d=3",
                "-f","lavfi","-i","sine=frequency=1000:sample_rate=48000:duration=1.5",
                "-map","0:v","-map","1:a","-map","2:a","-filter:a:1","volume=1.8",
                "-ac:a:1","2","-disposition:a:0","0","-disposition:a:1","default"])
            result=q.evaluate_files(media,media)
            self.assertFalse(result["pass"],result)
            self.assertTrue(any("multiple" in i.lower() or "ambiguous" in i.lower() for i in result["issues"]))

    def test_internal_audio_timestamp_gap_fails(self):
        with tempfile.TemporaryDirectory() as d:
            media=self.render(d,"gap.mp4",["-f","lavfi","-i","sine=frequency=440:sample_rate=48000:duration=3",
                "-map","0:v","-map","1:a","-af","volume=5.7dB","-bsf:a","setts=pts='if(gt(PTS,48000),PTS+19200,PTS)':dts='if(gt(DTS,48000),DTS+19200,DTS)'"])
            result=q.evaluate_files(media,media)
            self.assertFalse(result["pass"],result)
            self.assertTrue(any("gap" in i or "discontinu" in i for i in result["issues"]),result["issues"])

    def test_container_duration_cannot_substitute_for_video_end(self):
        # MKV can omit stream.duration: the format duration is the longest
        # stream, not the video end. Here the audible track overruns by 1.5s.
        with tempfile.TemporaryDirectory() as d:
            media=self.render(d,"overrun.mkv",["-f","lavfi","-i","sine=frequency=440:sample_rate=48000:duration=4.5",
                "-map","0:v","-map","1:a","-af","volume=5.7dB"])
            result=q.evaluate_files(media,media)
            self.assertFalse(result["pass"],result)
            self.assertTrue(any("video end" in i or "video duration" in i or "end mismatch" in i for i in result["issues"]),result["issues"])

    def test_aligned_container_without_stream_duration_remains_supported(self):
        with tempfile.TemporaryDirectory() as d:
            media=self.render(d,"aligned.mkv",["-f","lavfi","-i","sine=frequency=440:sample_rate=48000:duration=3",
                "-map","0:v","-map","1:a","-af","volume=5.7dB"])
            result=q.evaluate_files(media,media)
            self.assertTrue(result["pass"],result["issues"])
            self.assertEqual(result["output"]["duration_source"],"video_packet_pts")
