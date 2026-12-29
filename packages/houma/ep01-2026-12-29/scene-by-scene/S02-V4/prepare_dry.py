"""Rebuild exact previous approved D031 dry waveform from archival source and cue."""
from scipy.io import wavfile
import numpy as np,hashlib,pathlib
a=pathlib.Path('output/S02-dry.wav');b=pathlib.Path('audio/D031-owner-corrected-48k.wav');out=pathlib.Path('output/S02-D031-corrected-dry-recovered.wav')
sr,x=wavfile.read(a);sr2,v=wavfile.read(b)
assert sr==sr2==48000 and len(x)==4196000 and len(v)==166883
z=x.astype('int32')<<16;z[2584000:2750883,0]=v;z[2584000:2750883,1]=v
wavfile.write(out,sr,z)
sha=hashlib.sha256(out.read_bytes()).hexdigest();assert sha=='6d4e3a4b181f0ffa156376fd3e2bb8ae9191fc4701850ec634c34b3e659c2c8d',sha
print(sha)
