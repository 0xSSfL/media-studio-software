"""Compare actual output pixels + receipts. Pillow and NumPy already available on Studio cloud."""
import sys,json,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from contract import digest
def rows(p):
    lines=[json.loads(x) for x in (p/'timings.jsonl').read_text().splitlines()]
    return [x for x in lines if 'i' in x]
a,b=map(Path,sys.argv[1:])
ra,rb=rows(a),rows(b)
assert len(ra)==len(rb)>0
for x,y in zip(ra,rb):
    assert x['edit']==y['edit'] and x['i']==y['i'] and x['source']==y['source']
    n=f"{x['i']:02d}.png";u,v=a/n,b/n
    assert digest(u)==x['png_sha'] and digest(v)==y['png_sha']
    assert np.array_equal(np.asarray(Image.open(u).convert('RGBA')),np.asarray(Image.open(v).convert('RGBA'))),n
    print(n,'pixel-exact',round(x['render_s'],3),'->',round(y['render_s'],3),'seconds')
print("TOTAL render-op",sum(x['render_s'] for x in ra),sum(x['render_s'] for x in rb))
