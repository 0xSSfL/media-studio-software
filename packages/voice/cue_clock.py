"""Measured renderer aperture clock, recovered from D31 aligned production.

This reads the processed stems' existing numeric amplitude envelopes; it is
not speech synthesis, phoneme alignment, a voice-identity check or listening.
Only measured full/per-scene cue data should be supplied. No forecast rows.
"""
import bisect
import json
import math
import re
from pathlib import Path


def _finite(value):
    return type(value) in (int,float) and math.isfinite(value)


class CueClock:
    def __init__(self,path,*,sample_fps=24):
        if type(sample_fps) is not int or not 1<=sample_fps<=120:
            raise ValueError('sample_fps must be a positive integer up to 120')
        self.sample_fps=sample_fps
        self.rows=json.loads(Path(path).read_text())
        if not isinstance(self.rows,list) or not self.rows:
            raise ValueError('expected nonempty measured cue rows')
        self.by={};seen=set();previous_start=0.0
        for i,r in enumerate(self.rows):
            if not isinstance(r,dict):
                raise ValueError(f'cue {i}: expected object')
            line,actor=r.get('line'),r.get('character')
            start,end=r.get('start'),r.get('end')
            if not isinstance(line,str) or not line.strip() or line in seen or not isinstance(actor,str) or not actor.strip():
                raise ValueError(f'cue {i}: missing or duplicate identifiers')
            if not _finite(start) or not _finite(end) or start<previous_start or end<=start:
                raise ValueError(f'cue {i}: invalid or unsorted timeline')
            digest=r.get('processed_sha256'); envelope=r.get('envelope')
            if r.get('forecast_only') or not isinstance(digest,str) or not re.fullmatch(r'[0-9a-fA-F]{64}',digest):
                raise ValueError(f'cue {i}: expected actual processed stem hash, not forecast')
            if (not isinstance(envelope,list) or not envelope or
                len(envelope)!=math.ceil((end-start)*sample_fps-1e-7) or
                not all(_finite(v) and 0<=v<=1 for v in envelope)):
                raise ValueError(f'cue {i}: invalid measured amplitude envelope or sample clock')
            rows=self.by.setdefault(actor,[])
            if rows and rows[-1]['end']>start:
                raise ValueError(f'cue {i}: overlapping rows for one character')
            rows.append(r);seen.add(line);previous_start=start
        self.starts={k:[x['start'] for x in v] for k,v in self.by.items()}
    def speech(self,actor,t):
        if not _finite(t):raise ValueError('time must be finite')
        a=self.by.get(actor,[])
        if not a:return 0.
        i=bisect.bisect_right(self.starts[actor],t)-1
        if i<0 or t>=a[i]['end']:return 0.
        r=a[i];j=min(len(r['envelope'])-1,max(0,int((t-r['start'])*self.sample_fps)))
        return float(r['envelope'][j])
    def active(self,t):
        if not _finite(t):raise ValueError('time must be finite')
        return [x['line'] for x in self.rows if x['start']<=t<x['end']]
