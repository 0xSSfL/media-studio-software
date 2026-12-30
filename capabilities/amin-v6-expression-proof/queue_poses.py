"""Expand one semantic edit to all four native shape-key groups without drivers."""
import json,sys
from pathlib import Path
def expand(manifest,poses):
    groups=manifest['keys']
    out=[]
    for pose in poses:
        shape=pose.get('shape',{})
        if not set(shape)<=set(k for k in groups if '__' not in k):raise KeyError(shape)
        if not all(type(x) in (float,int) and 0<=x<=1 for x in shape.values()):raise ValueError(shape)
        out.append(dict(view_deg=pose.get('view_deg',0),shape={alias:shape.get(alias.split('__')[0],0) for alias in groups}))
    return out
if __name__=='__main__':
    m,p,o=map(Path,sys.argv[1:])
    with o.open('x') as f:json.dump(expand(json.loads(m.read_text()),json.loads(p.read_text())),f,indent=1)

