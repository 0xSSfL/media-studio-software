import hashlib, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import studio
class T(unittest.TestCase):
    def test_doctor_report_only(self):
        d = studio.doctor(); self.assertIn("core", d["profiles"]); self.assertEqual(d["models"]["fihria"]["status"][:7], "BLOCKED")
    def test_full_union_not_merged(self):
        self.assertIn("clipping", studio.check_profile("full"))
    def test_plan_no_mutation(self):
        p = studio.plan("core"); self.assertIn("report-only", p["note"])
    def test_safe_path(self):
        for bad in ("../x", "/etc/passwd"):
            with self.assertRaises(ValueError): studio.safe_rel(bad)

    def test_verify_rejects_partial(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td); (src/"a.txt").write_text("hi")
            man = {"files":[{"path":"a.txt","size":5,"sha256":"0"*64}]}
            mp = src/"m.json"; mp.write_text(json.dumps(man))
            with self.assertRaises(ValueError): studio.verify_manifest(mp, src)
if __name__ == "__main__": unittest.main()

class Red(unittest.TestCase):

    def test_ancestor_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            src, outside = Path(td)/"src", Path(td)/"outside"
            src.mkdir(); outside.mkdir(); (outside/"a.txt").write_text("hello")
            (src/"parent").symlink_to(outside, target_is_directory=True)
            man={"files":[{"path":"parent/a.txt","size":5,"sha256":hashlib.sha256(b"hello").hexdigest()}]}
            mp=Path(td)/"m.json"; mp.write_text(json.dumps(man))
            with self.assertRaises(ValueError): studio.verify_manifest(mp, src)
            with self.assertRaises(SystemExit): studio.restore(mp, src, Path(td)/"dest")

    def test_manifest_strict(self):
        with tempfile.TemporaryDirectory() as td:
            for bad in ({"files":[{"path":"a","size":True,"sha256":"0"*64}]},
                        {"files":[{"path":"a","size":-1,"sha256":"0"*64}]},
                        {"files":[{"path":"A","size":0,"sha256":"0"*64},{"path":"a","size":0,"sha256":"0"*64}]},
                        {"files":[{"path":"a","size":0,"sha256":"zz"}]}):
                mp=Path(td)/"m.json"; mp.write_text(json.dumps(bad))
                with self.assertRaises(ValueError): studio.load_manifest(mp)
    def test_full_expands_independent(self):
        p=studio.plan("full"); self.assertIn("animation", p["expands_to"]); self.assertIn("clipping", p["expands_to"])
        self.assertNotEqual(p["generations"]["animation"], p["generations"]["clipping"])

class Red2(unittest.TestCase):
    def test_root_ancestor_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            real=Path(td)/"real"; (real/"source").mkdir(parents=True)
            (real/"source"/"a.txt").write_text("hello")
            link=Path(td)/"link"; link.symlink_to(real, target_is_directory=True)
            man={"files":[{"path":"a.txt","size":5,"sha256":hashlib.sha256(b"hello").hexdigest()}]}
            mp=Path(td)/"m.json"; mp.write_text(json.dumps(man))
            with self.assertRaises(ValueError): studio.verify_manifest(mp, link/"source")
            with self.assertRaises(SystemExit): studio.restore(mp, real/"source", link/"dest")
    def test_ads_and_reserved(self):
        for bad in ("folder/data:stream","CON.txt","a /b","a./b"):
            with self.assertRaises(ValueError): studio.safe_rel(bad)

class Red3(unittest.TestCase):

    pass
