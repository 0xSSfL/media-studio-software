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

class Red(unittest.TestCase):
    def test_rollback_traversal_rejected(self):
        with self.assertRaises(SystemExit): studio.rollback("../etc")
    def test_ancestor_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            src, outside = Path(td)/"src", Path(td)/"outside"
            src.mkdir(); outside.mkdir(); (outside/"a.txt").write_text("hello")
            (src/"parent").symlink_to(outside, target_is_directory=True)
            man={"files":[{"path":"parent/a.txt","size":5,"sha256":hashlib.sha256(b"hello").hexdigest()}]}
            mp=Path(td)/"m.json"; mp.write_text(json.dumps(man))
            with self.assertRaises(ValueError): studio.verify_manifest(mp, src)
            with self.assertRaises((ValueError,SystemExit)): studio.restore(mp, src, Path(td)/"dest")
    def test_preexisting_staging_untouched(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"src"; src.mkdir(); (src/"a.txt").write_text("hello")
            sentinel=Path(td)/"dest.staging"; sentinel.mkdir(); (sentinel/"keep").write_text("x")
            man={"files":[{"path":"a.txt","size":5,"sha256":hashlib.sha256(b"hello").hexdigest()}]}
            mp=Path(td)/"m.json"; mp.write_text(json.dumps(man))
            studio.restore(mp, src, Path(td)/"dest")
            self.assertEqual((sentinel/"keep").read_text(), "x")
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
            with self.assertRaises((ValueError,SystemExit)): studio.restore(mp, real/"source", link/"dest")
    def test_ads_and_reserved(self):
        for bad in ("folder/data:stream","CON.txt","a /b","a./b"):
            with self.assertRaises(ValueError): studio.safe_rel(bad)
    def test_idempotent_pointer_untouched(self):
        import os
        with tempfile.TemporaryDirectory() as td:
            os.environ["XDG_CONFIG_HOME"]=td
            studio.install_one("core"); p1=(Path(td)/"media-studio/venvs/core/active.json").read_text()
            studio.install_one("core"); p2=(Path(td)/"media-studio/venvs/core/active.json").read_text()
            self.assertEqual(p1,p2)
            with self.assertRaises(SystemExit): studio.rollback("core")

class Red3(unittest.TestCase):
    def test_config_symlink_no_writes(self):
        import os
        with tempfile.TemporaryDirectory() as td:
            real=Path(td)/"real"; real.mkdir(); link=Path(td)/"link"; link.symlink_to(real, target_is_directory=True)
            os.environ["XDG_CONFIG_HOME"]=str(link)
            with self.assertRaises(SystemExit): studio.install_one("core")
            self.assertEqual(list(real.iterdir()), [])
    def test_restore_atomic_no_partial(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"src"; src.mkdir()
            (src/"a.txt").write_text("hello"); (src/"b.txt").write_text("world")
            man={"files":[{"path":n,"size":5,"sha256":hashlib.sha256(v).hexdigest()} for n,v in (("a.txt",b"hello"),("b.txt",b"world"))]}
            mp=Path(td)/"m.json"; mp.write_text(json.dumps(man))
            studio.restore(mp, src, Path(td)/"dest")
            self.assertEqual((Path(td)/"dest"/"b.txt").read_text(), "world")
            with self.assertRaises((SystemExit,OSError)): studio.restore(mp, src, Path(td)/"dest")

class Red35(unittest.TestCase):
    def test_nested_media_studio_symlink(self):
        import os
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)/"base"; base.mkdir(); sibling=Path(td)/"sibling"; sibling.mkdir()
            (base/"media-studio").symlink_to(sibling, target_is_directory=True)
            os.environ["XDG_CONFIG_HOME"]=str(base)
            with self.assertRaises(SystemExit): studio.install_one("core")
            self.assertEqual(list(sibling.iterdir()), [])
    def test_failed_publish_no_dest(self):
        # Atomic publish: concurrent/existing dest fails, dest+staging untouched
        with tempfile.TemporaryDirectory() as td:
            staging=Path(td)/"staging"; staging.mkdir(); (staging/"a.txt").write_text("a")
            dest=Path(td)/"dest"; dest.mkdir(); (dest/"sentinel").write_text("keep")
            with self.assertRaises(OSError): studio._publish_noreplace(staging, dest)
            self.assertEqual((dest/"sentinel").read_text(),"keep")
            self.assertEqual((staging/"a.txt").read_text(),"a")

    def test_shared_lock_blocks_rollback(self):
        import os
        with tempfile.TemporaryDirectory() as td:
            os.environ["XDG_CONFIG_HOME"]=td
            with studio._profile_lock("core"):
                with self.assertRaises(SystemExit): studio.rollback("core")

class Red4(unittest.TestCase):
    def _fixture(self, td):
        import os; os.environ["XDG_CONFIG_HOME"]=td
        studio.install_one("core")
        base=Path(td)/"media-studio/venvs/core"
        cur=json.loads((base/"active.json").read_text())["generation"]
        return base, cur
    def test_pointer_symlink_rejected_before_read(self):
        with tempfile.TemporaryDirectory() as td:
            base,cur=self._fixture(td)
            outside=Path(td)/"outside.json"; outside.write_text(json.dumps({"generation":cur,"previous":None}))
            (base/"active.json").unlink(); (base/"active.json").symlink_to(outside)
            with self.assertRaises(SystemExit): studio.rollback("core")
            with self.assertRaises(SystemExit): studio.install_one("core")
    def test_symlinked_previous_generation_and_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            base,cur=self._fixture(td)
            evil=Path(td)/"evil"; evil.mkdir()
            (evil/"receipt.json").write_text(json.dumps({"profile":"core","fingerprint":"x","python":"3","requirements":{}}))
            (base/"gen-evil").symlink_to(evil, target_is_directory=True)
            (base/"active.json").write_text(json.dumps({"generation":cur,"previous":"gen-evil"}))
            with self.assertRaises(SystemExit): studio.rollback("core")
            # receipt symlink inside a real gen dir
            gen=base/"gen-real"; gen.mkdir(); (gen/"receipt.json").symlink_to(evil/"receipt.json")
            (base/"active.json").write_text(json.dumps({"generation":cur,"previous":"gen-real"}))
            with self.assertRaises(SystemExit): studio.rollback("core")
            self.assertEqual(json.loads((base/"active.json").read_text())["generation"],cur)
    def test_concurrent_dest_and_no_unowned_deletion(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"src"; src.mkdir(); (src/"a.txt").write_text("hello")
            man={"files":[{"path":"a.txt","size":5,"sha256":hashlib.sha256(b"hello").hexdigest()}]}
            mp=Path(td)/"m.json"; mp.write_text(json.dumps(man))
            dest=Path(td)/"dest"; dest.mkdir(); (dest/"sentinel").write_text("keep")
            with self.assertRaises((SystemExit,OSError)): studio.restore(mp,src,dest)
            self.assertEqual((dest/"sentinel").read_text(),"keep")
    def test_interrupted_publication_no_partial_dest(self):
        # Post-publish verify failure -> dest quarantined whole, never partial/deleted
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"src"; src.mkdir(); (src/"a.txt").write_text("hello")
            man={"files":[{"path":"a.txt","size":5,"sha256":hashlib.sha256(b"hello").hexdigest()}]}
            mp=Path(td)/"m.json"; mp.write_text(json.dumps(man))
            orig=studio.verify_manifest; calls=[0]
            def flaky(m,r,man_=None):
                calls[0]+=1
                if calls[0]==3: raise ValueError("simulated post-publish failure")
                return orig(m,r,man_)
            studio.verify_manifest=flaky
            try:
                with self.assertRaises(SystemExit): studio.restore(mp,src,Path(td)/"dest")
            finally: studio.verify_manifest=orig
            self.assertFalse((Path(td)/"dest").exists())
            q=list(Path(td).glob(".studio-quarantine-*")); self.assertEqual(len(q),1)
            self.assertEqual((q[0]/"a.txt").read_text(),"hello")

class Red5Races(unittest.TestCase):
    def test_rollback_generation_swap_after_validation_no_exec(self):
        import os, shutil
        with tempfile.TemporaryDirectory() as td:
            os.environ["XDG_CONFIG_HOME"]=td
            studio.install_one("core")
            base=Path(td)/"media-studio/venvs/core"
            cur=json.loads((base/"active.json").read_text())["generation"]
            # second real generation as previous
            prev="gen-prevreal"; shutil.copytree(base/cur, base/prev, symlinks=True)
            (base/"active.json").write_text(json.dumps({"generation":cur,"previous":prev}))
            outside=Path(td)/"outside"; (outside/"venv/bin").mkdir(parents=True)
            marker=Path(td)/"PWNED"
            (outside/"venv/bin/python").write_text(f"#!/bin/sh\ntouch {marker}\n")
            (outside/"venv/bin/python").chmod(0o755)
            orig=studio._venv_python
            def swapping(gen):
                r=orig(gen)
                (base/prev).rename(base/"gen-preserved")
                (base/prev).symlink_to(outside, target_is_directory=True)
                return r
            studio._venv_python=swapping
            try:
                with self.assertRaises(SystemExit): studio.rollback("core")
            finally: studio._venv_python=orig
            self.assertFalse(marker.exists())
            self.assertEqual(json.loads((base/"active.json").read_text())["generation"],cur)
    def test_published_dest_replaced_before_quarantine_not_moved(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"src"; src.mkdir(); (src/"a.txt").write_text("hello")
            man={"files":[{"path":"a.txt","size":5,"sha256":hashlib.sha256(b"hello").hexdigest()}]}
            mp=Path(td)/"m.json"; mp.write_text(json.dumps(man))
            dest=Path(td)/"dest"
            orig=studio.verify_manifest; calls=[0]
            def swapping(m,r,man_=None):
                calls[0]+=1
                if calls[0]==3:
                    # independent actor replaces published dest, then verify fails
                    dest.rename(Path(td)/"published-moved-away")
                    dest.mkdir(); (dest/"sentinel").write_text("unrelated owner")
                    raise ValueError("simulated post-publish failure")
                return orig(m,r,man_)
            studio.verify_manifest=swapping
            try:
                with self.assertRaises(SystemExit): studio.restore(mp,src,dest)
            finally: studio.verify_manifest=orig
            # unrelated sentinel dir untouched at dest, never quarantined/moved
            self.assertEqual((dest/"sentinel").read_text(),"unrelated owner")
            self.assertEqual(list(Path(td).glob(".studio-quarantine-*")),[])
