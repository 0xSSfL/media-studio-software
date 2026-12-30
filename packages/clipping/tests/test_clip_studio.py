import py_compile, unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "clip_studio"

class TestClipStudioScripts(unittest.TestCase):
    def test_scripts_compile(self):
        for name in ("breakdown.py", "build_edit.py", "listen_back.py", "live_watcher.py"):
            py_compile.compile(str(SRC / name), doraise=True)

    def test_no_operational_data(self):
        for f in SRC.iterdir():
            if f.suffix in (".py", ".md", ".json"):
                text = f.read_text()
                self.assertNotIn("workspace/clipping", text, f.name)

if __name__ == "__main__":
    unittest.main()
