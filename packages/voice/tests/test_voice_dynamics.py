import hashlib, math, struct, tempfile, unittest, wave
from pathlib import Path
from voice_dynamics import envelope, level
class VoiceDynamicsTests(unittest.TestCase):
 def test_exact_file_hash_closes_mouth_in_silence(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'fixture.wav'
   samples=[0]*6000+[round(10000*math.sin(2*math.pi*i/80)) for i in range(12000)]+[0]*6000
   with wave.open(str(p),'wb') as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(24000);w.writeframes(struct.pack('<'+'h'*len(samples),*samples))
   c=envelope(p);self.assertEqual(c['sha256'],hashlib.sha256(p.read_bytes()).hexdigest());self.assertEqual(c['fps'],24)
   self.assertEqual(level(c,0),0);self.assertGreater(level(c,10),0);self.assertEqual(level(c,23),0);self.assertEqual(level(c,55),0)
   self.assertEqual(level(c,5,10),0);self.assertIn('not_word_or_phoneme',c['source'])
