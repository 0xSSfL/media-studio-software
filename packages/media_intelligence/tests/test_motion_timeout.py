import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import qa_runner

@unittest.skipUnless(os.name=="posix" and qa_runner.np is not None,"POSIX NumPy fixture")
class TestMotionTimeout(unittest.TestCase):
    def test_blocked_read_obeys_deadline_and_reaps_child(self):
        with tempfile.TemporaryDirectory() as d:
            pidfile=Path(d)/"pid"
            fake=Path(d)/"stalled-decoder"
            fake.write_text("#!"+sys.executable+"\nimport os,time,pathlib,sys\npathlib.Path("+repr(str(pidfile))+").write_text(str(os.getpid())+chr(32)+str(time.monotonic()))\nsys.stdout.buffer.write(bytes(10));sys.stdout.flush();time.sleep(8)\n")
            fake.chmod(0o700)
            with patch.object(qa_runner,"FFMPEG",str(fake)):
                result=qa_runner.motion("fixture",[0],fps=24,timeout=.5)
            self.assertIn("timed out",result.get("error",""))
            pid, child_started=pidfile.read_text().split()
            self.assertLess(time.monotonic()-float(child_started),3.0)
            with self.assertRaises(ProcessLookupError):
                os.kill(int(pid),0)

    def test_package_import_can_invoke_motion(self):
        import subprocess
        repo=Path(__file__).resolve().parents[3]
        proc=subprocess.run([sys.executable,"-B","-c",
              "from packages.media_intelligence import qa_runner as q; q.FFMPEG='missing-ffmpeg-binary'; "
              "assert 'error' in q.motion('fixture',[0],fps=24,timeout=.5)"],
             cwd=repo,capture_output=True,text=True,timeout=15)
        self.assertEqual(proc.returncode,0,proc.stderr)
