import sys,time,runpy,hashlib,json,statistics
# Same frames, source, uncached inputs and drawing settings; isolate caching only.
from pathlib import Path
from PIL import Image
ids=[7,31,38,99,124,144,151,162,187,223,249,258,266,277,284,303,321,329,336,368,377,388,396,399,418,425,437,443]
import subprocess
ret={}
if len(sys.argv)>1:
 mode=sys.argv[1]
 m=runpy.run_path('morning.py'); times=[];sums=[]
 if mode=='uncached':m['bare_material'].__wrapped__.__globals__['field']=m['field'].__wrapped__
 for i in ids:
  st=time.perf_counter();im,r=m['render'](i);times.append(time.perf_counter()-st);sums.append(hashlib.sha256(im.tobytes()).hexdigest())
 ret[mode]=dict(total=sum(times),median=statistics.median(times),times=times,sums=sums)
 print(mode,sum(times),statistics.median(times),flush=True)
 Path('times-'+mode+'.json').write_text(json.dumps(ret[mode]))
 sys.exit(0)
for mode in ('uncached','cached'):
 subprocess.run([sys.executable,'-B',__file__,mode],check=True)
 ret[mode]=json.load(open('times-'+mode+'.json'))
print([f for f,a,b in zip(ids,ret['uncached']['sums'],ret['cached']['sums']) if a!=b])
assert ret['uncached']['sums']==ret['cached']['sums']
Path('benchmark.json').write_text(json.dumps(dict(frames=ids,**ret),indent=2))
