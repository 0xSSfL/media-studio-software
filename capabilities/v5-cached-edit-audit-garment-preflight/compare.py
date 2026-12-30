"""Compare actual benchmark runs in the order cold, keep, draft. Needs Pillow and NumPy."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image

def read_run(p,mode):
    records=[json.loads(l) for l in (p/'timings.jsonl').read_text().splitlines()]
    if len(records)!=7 or any(r["mode"]!=mode for r in records): raise ValueError(mode)
    frames=[]
    for i,r in enumerate(records[1:]):
        png=p/f"{i:02d}.png"
        if r["i"]!=i or hashlib.sha256(png.read_bytes()).hexdigest()!=r["png_sha"]:
            raise ValueError(png)
        with Image.open(png) as pic:
            if pic.size!=(320,320): raise ValueError(pic.size)
            frames.append(np.asarray(pic.convert("RGBA"),dtype=np.int16))
    return records,frames
def delta(x,y):
    d=np.abs(x-y)
    return {"pixels":int(np.any(d,axis=2).sum()),"max":int(d.max()),"mae":float(d.mean())}
modes=["cold","keep","draft"]
if len(sys.argv)!=4: raise ValueError("Provide three run folders (cold, keep, draft)")
runs={m:read_run(Path(p),m) for m,p in zip(modes,sys.argv[1:])}
out={}
ref=runs["cold"][1]
for mode,(records,frames) in runs.items():
    if [r["edit"] for r in records[1:]]!=[r["edit"] for r in runs["cold"][0][1:]]:
        raise ValueError("Edit mismatch")
    out[mode]=dict(decoded_rgba_sha256=[hashlib.sha256(f.astype(np.uint8).tobytes()).hexdigest() for f in frames],
                   deltas_vs_cold=[delta(x,y) for x,y in zip(ref,frames)],
                   vs_previous=[delta(x,y) for x,y in zip(frames,frames[1:])],
                   reset_vs_start=delta(frames[0],frames[-1]),
                   peak_KiB=max(r["peak_KiB"] for r in records),
                   total_render_s=sum(r["render_s"] for r in records[1:]))
print(json.dumps(out,indent=2))
if any(x["pixels"] for x in out["keep"]["deltas_vs_cold"]):
    raise SystemExit("Full-UV cache differs from cold. Inspect before use.")
if any(r["reset_vs_start"]["pixels"] or any(x["pixels"]==0 for x in r["vs_previous"]) for r in out.values()):
    raise SystemExit("Unexpected stale output or reset difference")

