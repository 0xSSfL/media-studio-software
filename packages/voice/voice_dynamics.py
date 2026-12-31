"""Offline dialogue activity cues from the exact stem, not phoneme alignment.

Use these cues only for coarse aperture, gesture accents and listening poses.
No duration-based word guesses; a missing word alignment remains a GAP.
"""
import hashlib, math, struct, subprocess
from pathlib import Path

def envelope(stem, fps=24, sample_rate=24000):
    stem=Path(stem)
    sha=hashlib.sha256(stem.read_bytes()).hexdigest()
    raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(stem),"-ac","1","-ar",str(sample_rate),"-f","s16le","-"])
    pcm=struct.unpack("<"+"h"*(len(raw)//2),raw)
    hop=sample_rate/fps
    rms=[]
    for i in range(math.ceil(len(pcm)/hop)):
        a=pcm[round(i*hop):round((i+1)*hop)]
        rms.append(math.sqrt(sum(v*v for v in a)/max(1,len(a))))
    peak=max(rms,default=0)
    noise=max(35,peak*.045)
    levels=[0 if r<noise else min(1,max(.16,(r/max(1,peak))**.65)) for r in rms]
    return {"schema":"stem-activity/1","sha256":sha,"fps":fps,"source":"measured_rms_not_word_or_phoneme_alignment","levels":levels,"duration":len(pcm)/sample_rate}

def level(cue, frame, start=0):
    i=frame-start
    return cue["levels"][i] if 0<=i<len(cue["levels"]) else 0.
