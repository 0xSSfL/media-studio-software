import tempfile,unittest,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from oidn_ldr import read_pfm,write_pfm,denoise
class Test(unittest.TestCase):
 def test_axis_color_roundtrip(self):
  a=np.arange(36,dtype=np.float32).reshape(3,4,3)/36
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'x.pfm';write_pfm(p,a);np.testing.assert_array_equal(read_pfm(p),a)
 def test_truncated_pfm(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'x.pfm';p.write_bytes(b'PF\n2 3\n-1\n'+b'\x00'*12)
   with self.assertRaises(ValueError):read_pfm(p)
 def test_input_overwrite_rejected(self):
  with self.assertRaises(ValueError):denoise('same.png','same.png','unknown')
if __name__=='__main__':unittest.main()
