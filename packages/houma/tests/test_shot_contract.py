import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dot"))
from shot_contract import *
class TestContract(unittest.TestCase):
    def test_cut(self):
        s=Sequence([Shot("a",24,"setup","eye"),Shot("b",12,"payoff","prop")],{"release":24})
        self.assertEqual(s.at(23)[0].name,"a");self.assertEqual(s.at(24)[0].name,"b")
        self.assertFalse(s.occurred(23,"release"));self.assertTrue(s.occurred(24,"release"))
        with self.assertRaises(IndexError):s.at(36)
    def test_holds(self):
        self.assertEqual(choice(7,[(0,"fear"),(8,"relief")]),"fear")
    def test_focus(self):
        self.assertFalse(validate_focus((100,100,110,110),(960,540))["pass"])
        self.assertTrue(validate_focus((100,100,190,170),(960,540))["pass"])
        self.assertFalse(validate_focus((950,100,1100,200),(960,540))["pass"])
    def test_actual_alpha(self):
        from PIL import Image,ImageDraw
        a=Image.new("L",(40,40));ImageDraw.Draw(a).rectangle((10,4,25,19),fill=255)
        self.assertEqual(alpha_edge(a,.5,"right"),(25,12))
        self.assertEqual(alpha_edge(a,.5,"left"),(10,12))
        with self.assertRaises(ValueError):alpha_edge(Image.new("L",(5,5)),.5)
if __name__=="__main__":unittest.main()
