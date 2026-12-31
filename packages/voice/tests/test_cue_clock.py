import json, math, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cue_clock import CueClock

class TestMeasuredCueClock(unittest.TestCase):
    def row(self,line='L1',character='A',start=1,end=1.125):
        return dict(line=line,character=character,start=start,end=end,envelope=[.1,.5,.9],processed_sha256='a'*64)
    def create(self,rows,rate=24):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'rows.json';f.write_text(json.dumps(rows));return CueClock(f,sample_fps=rate)
    def test_half_open_clock_with_two_speakers(self):
        clock=self.create([self.row(),self.row('L2','B')]);self.assertEqual(clock.active(1),['L1','L2']);self.assertEqual(clock.speech('A',1),.1);self.assertEqual(clock.speech('A',1.05),.5);self.assertEqual(clock.speech('B',1.09),.9);self.assertEqual(clock.active(1.125),[]);self.assertEqual(clock.speech('A',1.125),0);self.assertEqual(clock.speech('C',1.05),0)
    def test_invalid_rows_rejected(self):
        for changes in ({'forecast_only':True},{'processed_sha256':'bad'},{'envelope':[.1]},{'envelope':[.1,.5,1.2]},{'start':math.nan},{'end':1},{'character':''}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):self.create([{**self.row(),**changes}])
    def test_unsorted_overlap_and_duplicate_line_rejected(self):
        for rows in ([self.row('L1','A',2,2.125),self.row('L2','A',1,1.125)],[self.row(),self.row('L2','A',1.05,1.175)],[self.row(),self.row('L1','B')]):
            with self.assertRaises(ValueError):self.create(rows)
    def test_explicit_envelope_clock(self):
        c=self.create([{**self.row(), 'envelope':[.3,.6,.9,.1], 'end':1.125}],rate=30);self.assertEqual(c.speech('A',1.07),.9)
