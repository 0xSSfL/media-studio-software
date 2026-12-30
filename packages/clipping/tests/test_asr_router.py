import py_compile, unittest
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src" / "asr_router"
class TestAsrRouter(unittest.TestCase):
    def test_compile(self):
        for n in ("router.py", "fihria_authority.py"):
            py_compile.compile(str(SRC / n), doraise=True)
    def test_no_fixed_port_or_global_tmp(self):
        t = (SRC / "fihria_authority.py").read_text()
        self.assertNotIn("18099", t); self.assertNotIn("/tmp/fihria", t)
        self.assertIn("FIHRIA_RUNTIME_DIR", t)
    def test_gpl_isolation_documented(self):
        t = (SRC / "router.py").read_text()
        self.assertIn("GPL-3.0-or-later", t); self.assertIn("isolated subprocess", t)
        self.assertIn("captions", t)  # abstain policy present
if __name__ == "__main__":
    unittest.main()
