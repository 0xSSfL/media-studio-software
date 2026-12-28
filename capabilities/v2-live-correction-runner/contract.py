"""Strict data-only manifest validator. No arbitrary code or path traversal."""
from pathlib import Path
import hashlib,json, math
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''): h.update(chunk)
    return h.hexdigest()
def fields(d, names):
    if not isinstance(d,dict) or set(d)!=set(names.split()): raise ValueError(f'Expected fields {names}')
def rel(root,s):
    if not isinstance(s,str) or not s or Path(s).is_absolute() or '..' in Path(s).parts: raise ValueError('unsafe asset path')
    p=(root/s).resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file(): raise ValueError('asset outside root or not regular file')
    return p
def number(x,lo,hi):
    if type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi: raise ValueError('number out of range')
def name(s):
    if not isinstance(s,str) or not 0<len(s)<=256: raise ValueError('invalid name')
def load(root,manifest,queue):
    root=Path(root).resolve(strict=True)
    m=json.loads(Path(manifest).read_text()); q=json.loads(Path(queue).read_text())
    fields(m,'source sha256 scene assets camera orbit offsets ramps keys garment')
    source=rel(root,m['source'])
    if source.suffix!='.blend' or digest(source)!=m['sha256']: raise ValueError('source hash mismatch')
    name(m['scene']);name(m['camera'])
    fields(m['orbit'],'center radius z aim')
    for k in ('center','aim'):
        if len(m['orbit'][k])!=3: raise ValueError('three coordinates required')
        for x in m['orbit'][k]:number(x,-10000,10000)
    number(m['orbit']['radius'],.001,10000);number(m['orbit']['z'],-10000,10000)
    if not isinstance(m['assets'],dict):raise ValueError('assets map required')
    assets={str(rel(root,p)):h for p,h in m['assets'].items()}
    for p,h in assets.items():
        if digest(Path(p))!=h: raise ValueError('asset hash mismatch')
    for k in ('offsets','ramps','keys'):
        if not isinstance(m[k],dict):raise ValueError('alias map required')
        for a,v in m[k].items():
            name(a)
            if k=='offsets': fields(v,'object axis');name(v['object']);number(v['axis'],0,2)
            if k=='offsets' and type(v['axis']) is not int: raise ValueError('axis must be integer')
            if k=='ramps':fields(v,'material node');name(v['material']);name(v['node'])
            if k=='keys':fields(v,'object key');name(v['object']);name(v['key'])
    if m['garment'] is not None:
        g=m['garment'];fields(g,'body garments excluded_materials');name(g['body'])
        if not isinstance(g['garments'],list) or not g['garments']:raise ValueError('garments')
        for n in g['garments']:name(n)
        if not isinstance(g['excluded_materials'],list) or any(type(i)!=int or i<0 for i in g['excluded_materials']):raise ValueError('material indices')
    validate_queue(m,q)
    return m,q,source,assets

def validate_queue(m,q):
    if not isinstance(q,list) or not 1<=len(q)<=24:raise ValueError('queue length')
    for job in q:
        if not isinstance(job,dict) or set(job)-{'view_deg','offset_mm','ramp_gain','shape'}:raise ValueError('unexpected edit')
        if 'view_deg' in job:number(job['view_deg'],-180,180)
        for edit,k,lo,hi in [('offset_mm','offsets',-25,25),('ramp_gain','ramps',.25,1.5),('shape','keys',0,1)]:
            vals=job.get(edit,{})
            if not isinstance(vals,dict) or set(vals)-set(m[k]):raise ValueError('unknown alias')
            for x in vals.values():number(x,lo,hi)
