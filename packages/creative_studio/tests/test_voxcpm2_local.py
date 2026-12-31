"""Offline stub-runtime tests; never load/download real model files."""
import contextlib
import io
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from creative_studio import voxcpm2_local as V

STUB = """#!/usr/bin/env python3
import json,os,sys,wave
a=sys.argv[1:]
o=a[a.index('-o')+1]
with wave.open(o,'wb') as w:
 w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000)
 w.writeframes(b'\\x01\\x00'*4800)
with open('stub-received.json','w') as f:
 json.dump({'argv':a,'env':dict(os.environ)},f)
"""

def pin(p):
    return (p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())

@unittest.skipUnless(sys.platform == "linux", "pinned local runtime is Linux-only")
class LocalVoxTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.runtime=self.root/'runtime'
        self.model=self.root/'model'
        self.runtime.mkdir();self.model.mkdir()
        self.exe=self.runtime/'llama-tts';self.exe.write_text(STUB);self.exe.chmod(0o700)
        for name in V.MODEL_FILES:(self.model/name).write_bytes(b'fake-model-'+name.encode())
        self.pins={self.exe.name:pin(self.exe),**{name:pin(self.model/name) for name in V.MODEL_FILES}}
        self.output=self.root/'audition'
        self.kw=dict(runtime_dir=self.runtime,model_dir=self.model,output_dir=self.output,
                     description='A warm original fictional Moroccan woman',text='السلام عليكم',seed=42,frames=40,confirm_original_design=True)
        self.pin_patch=patch.object(V,'ARTIFACTS',self.pins);self.pin_patch.start()
        self.mem_patch=patch.object(V,'available_ram',return_value=8*1024**3);self.mem_patch.start()
    def tearDown(self):
        self.pin_patch.stop();self.mem_patch.stop();self.tmp.cleanup()
    def test_success_real_stub_argv_and_manifest(self):
        result=V.audition(**self.kw)
        self.assertEqual(result['status'],'success')
        self.assertTrue(result['original_fictional_no_reference'])
        self.assertEqual(result['audio']['sha256'],hashlib.sha256((self.output/'original.wav').read_bytes()).hexdigest())
        self.assertEqual(result,json.loads((self.output/'manifest.json').read_text()))
        data=json.loads((self.output/'stub-received.json').read_text())
        a=data['argv'];self.assertEqual(a[a.index('-p')+1],'(A warm original fictional Moroccan woman)السلام عليكم')
        self.assertEqual(a[a.index('-t')+1],'4')
        self.assertEqual(a[a.index('-ngl')+1],'0')
        self.assertEqual(a[a.index('-n')+1],'40')
        self.assertEqual(a[a.index('-s')+1],'42')
        self.assertNotIn('--speaker-file',a)
        self.assertNotIn('OPENAI_API_KEY',data['env'])
    def test_preserve_existing_output(self):
        self.output.mkdir();sentinel=self.output/'original.wav';sentinel.write_bytes(b'keep')
        with self.assertRaises((ValueError,FileExistsError)):V.audition(**self.kw)
        self.assertEqual(sentinel.read_bytes(),b'keep')
    def test_unverified_artifact_rejected_before_launch(self):
        (self.model/V.MODEL_FILES[0]).write_bytes(b'tampered')
        with self.assertRaises(ValueError):V.audition(**self.kw)
        self.assertFalse(self.output.exists())
    def test_missing_original_ack_rejected(self):
        self.kw['confirm_original_design']=False
        with self.assertRaises(ValueError):V.audition(**self.kw)
    def test_guard_constraints(self):
        for frames,seed in ((81,42),(0,42),(40,-1)):
            with self.subTest(frames=frames,seed=seed):
                with self.assertRaises(ValueError):V.audition(**dict(self.kw,frames=frames,seed=seed))
        with patch.object(V,'available_ram',return_value=4*1024**3):
            with self.assertRaises(ValueError):V.audition(**self.kw)
        self.assertFalse(self.output.exists())
    def test_nonzero_runtime_exit_preserves_failure_manifest(self):
        self.exe.write_text('#!/bin/sh\nexit 4\n');self.pins['llama-tts']=pin(self.exe)
        result=V.audition(**self.kw)
        self.assertEqual(result['status'],'failed')
        self.assertEqual(result['exit_code'],4)
        self.assertFalse((self.output/'original.wav').exists())
    def test_invalid_wav_not_successful(self):
        self.exe.write_text('#!/bin/sh\nexit 0\n');self.pins['llama-tts']=pin(self.exe)
        result=V.audition(**self.kw);self.assertEqual(result['status'],'failed')
        self.assertIn('audio_validation_error',result)
    def test_cli_entrypoint(self):
        args=["--runtime-dir",str(self.runtime),"--model-dir",str(self.model),
              "--output-dir",str(self.output),"--description","Original fictional warm voice",
              "--text","السلام عليكم","--confirm-original-design"]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(V.main(args),0)
        self.assertTrue((self.output/'original.wav').is_file())
    def test_no_reference_option(self):
        with self.assertRaises(TypeError):V.audition(**dict(self.kw,reference_audio='some.wav'))

if __name__=='__main__':unittest.main()
