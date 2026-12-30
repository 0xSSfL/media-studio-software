"""Unit test only the exact pure smoothing helper via its source AST.
No Blender or production assets, no import of the executable proof module.
This does not independently test retargeting or full physical contact.
"""
import ast
import pathlib
import unittest
P = pathlib.Path(__file__).resolve().parents[1] / "source" / "cleanup.py"
class ContactHelperTest(unittest.TestCase):
    def setUp(self):
        tree=ast.parse(P.read_text())
        f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="smooth")
        scope={}
        exec(compile(ast.Module(body=[f],type_ignores=[]),str(P),"exec"),scope)
        self.smooth=scope["smooth"]
    def test_clamping(self):
        self.assertEqual(self.smooth(-1),0)
        self.assertEqual(self.smooth(2),1)
    def test_midpoint(self):
        self.assertAlmostEqual(self.smooth(.5),.5)
    def test_monotonic_and_symmetric(self):
        x=[i/100 for i in range(101)]
        y=[self.smooth(v) for v in x]
        self.assertTrue(all(a<=b for a,b in zip(y,y[1:])))
        self.assertTrue(all(abs(self.smooth(v)+self.smooth(1-v)-1)<1e-12 for v in x))
if __name__=="__main__":
    unittest.main()
