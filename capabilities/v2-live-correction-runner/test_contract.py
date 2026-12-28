import unittest,tempfile,json,copy
from pathlib import Path
from contract import load,digest
class Tests(unittest.TestCase):
 def setUp(self):
    self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);(self.root/'a.blend').write_bytes(b'test');(self.root/'tex.exr').write_bytes(b'map')
    self.m=dict(source='a.blend',sha256=digest(self.root/'a.blend'),scene='Scene',assets={'tex.exr':digest(self.root/'tex.exr')},camera='Camera',orbit=dict(center=[0,0,0],radius=1,z=1,aim=[0,0,1]),offsets={'top':dict(object='Top',axis=2)},ramps={},keys={},garment=None)
    self.q=[{},dict(view_deg=-40,offset_mm={'top':-5})]
 def tearDown(self): self.t.cleanup()
 def check(self,m=None,q=None):
    p=self.root/'m.json';p.write_text(json.dumps(self.m if m is None else m));r=self.root/'q.json';r.write_text(json.dumps(self.q if q is None else q));return load(self.root,p,r)
 def test_valid(self):self.check()
 def test_unknown_edit(self):
    with self.assertRaises(ValueError):self.check(q=[{'python':'print(1)'}])
 def test_unknown_alias(self):
    with self.assertRaises(ValueError):self.check(q=[{'offset_mm':{'wrong':1}}])
 def test_hash(self):
    self.m['sha256']='0'*64
    with self.assertRaises(ValueError):self.check()
 def test_asset_hash(self):
    self.m['assets']['tex.exr']='0'*64
    with self.assertRaises(ValueError):self.check()
 def test_traversal(self):
    self.m['source']='../a.blend'
    with self.assertRaises(ValueError):self.check()
 def test_absolute(self):
    self.m['source']=str(self.root/'a.blend')
    with self.assertRaises(ValueError):self.check()
 def test_symlink(self):
    (self.root/'out').symlink_to('/etc/passwd');self.m['assets']={'out':'0'*64}
    with self.assertRaises(ValueError):self.check()
 def test_invalid_value(self):
    for v in ['0',True,360,float('nan')]:
      with self.assertRaises(ValueError):self.check(q=[{'view_deg':v}])
 def test_unknown_fields(self):
    self.m['unexpected']='x'
    with self.assertRaises(ValueError):self.check()
 def test_queue_empty(self):
    with self.assertRaises(ValueError):self.check(q=[])
if __name__=='__main__':unittest.main()
