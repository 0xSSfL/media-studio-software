import hashlib, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import studio
class T(unittest.TestCase):
    def test_doctor_report_only(self):
        d = studio.doctor(); self.assertIn("core", d["profiles"]); self.assertEqual(d["models"]["fihria"]["status"][:7], "BLOCKED")
    def test_full_union_not_merged(self):
        self.assertTrue(set(studio.PROFILES["clipping"]["req"]) <= set(studio.PROFILES["full"]["req"]))
    def test_plan_no_mutation(self):
        p = studio.plan("core"); self.assertIn("report-only", p["note"])
    def test_safe_path(self):
        for bad in ("../x", "/etc/passwd"):
            with self.assertRaises(ValueError): studio.safe_rel(bad)
    def test_restore_and_reject_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            src, dest = Path(td)/"src", Path(td)/"dest"; src.mkdir()
            (src/"a.txt").write_text("hello")
            man = {"files":[{"path":"a.txt","size":5,"sha256":hashlib.sha256(b"hello").hexdigest()}]}
            mp = Path(td)/"m.json"; mp.write_text(json.dumps(man))
            r = studio.restore(mp, src, dest)
            self.assertEqual((dest/"a.txt").read_text(), "hello"); self.assertTrue((src/"a.txt").exists())
            with self.assertRaises(SystemExit): studio.restore(mp, src, dest)
    def test_verify_rejects_partial(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td); (src/"a.txt").write_text("hi")
            man = {"files":[{"path":"a.txt","size":5,"sha256":"0"*64}]}
            mp = src/"m.json"; mp.write_text(json.dumps(man))
            with self.assertRaises(ValueError): studio.verify_manifest(mp, src)
if __name__ == "__main__": unittest.main()
