import json,hashlib,statistics,sys
import numpy as np
from pathlib import Path
from PIL import Image
a,b=map(Path,sys.argv[1:3])
def parse(path):
 rec=[json.loads(l)for l in (path/'timings.jsonl').read_text().splitlines()]
 frames=[]
 for r in rec[2:]:
  f=path/('%02d.png'%r['i'])
  assert hashlib.sha256(f.read_bytes()).hexdigest()==r['png_sha']
  with Image.open(f)as pic:
   assert pic.size==(320,320)
   frames.append(np.asarray(pic.convert('RGBA'),dtype=np.int16))
 return rec[2:],frames
ra,xa=parse(a);rb,xb=parse(b)
assert len(ra)==8 and len(rb)==2
assert [r["edit"]for r in ra[:2]]==[r["edit"]for r in rb]
assert {r['source'] for r in ra+rb}=={ra[0]['source']}
def diff(x,y):
 d=abs(x-y)
 return [int(d.any(axis=2).sum()),int(d.max()),float(d.mean())]
def imgsha(x):return hashlib.sha256(x.astype(np.uint8).tobytes()).hexdigest()
res=dict(warm_s=[round(r['render_s'],4)for r in ra],cold_s=[round(r['render_s'],4)for r in rb],warm_peak_KiB=max(r['peak_KiB']for r in ra),cold_peak_KiB=max(r['peak_KiB']for r in rb),warm_median_edited_s=statistics.median(r['render_s']for r in ra[1:7]),warm_decoded=[imgsha(x)for x in xa],cold_decoded=[imgsha(x)for x in xb],cold_warm_deltas=[diff(x,y)for x,y in zip(xa,xb)],vs_neutral=[diff(x,xa[0])for x in xa])
print(json.dumps(res,indent=1))
assert not any(d[0] for d in res['cold_warm_deltas'])
assert res['vs_neutral'][-1][0]==0 and all(d[0] for d in res['vs_neutral'][1:7])

