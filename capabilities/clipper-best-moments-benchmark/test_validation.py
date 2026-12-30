import math
import unittest
from score_benchmark import score
class Validation(unittest.TestCase):
    def test_duplicate_candidate_id_rejected(self):
        with self.assertRaises(ValueError):
            score({"candidates":[{"id":"same","start":i*10,"end":i*10+2,"rank":i,"selected":True} for i in range(6)],
                   "reference":[{"id":str(i),"start":i*10,"end":i*10+2} for i in range(6)]})
    def test_nonfinite_reference_rejected(self):
        with self.assertRaises(ValueError):
            score({"reference":[{"id":"x","start":0,"end":math.inf}]})
    def test_reversed_window_rejected(self):
        with self.assertRaises(ValueError):
            score({"candidates":[{"id":"x","start":2,"end":0,"rank":1,"selected":True}]})
