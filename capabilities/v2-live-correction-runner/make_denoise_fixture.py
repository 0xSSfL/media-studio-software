# Synthetic regression only, explicitly saved to a new test directory.
import bpy,sys,json,hashlib
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1])
out.mkdir(exist_ok=False)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.use_denoising=True
p=out/'fixture.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(p))
h=hashlib.sha256(p.read_bytes()).hexdigest()
m=dict(source=p.name,sha256=h,scene=s.name,assets={},camera=s.camera.name,
       orbit=dict(center=[0,0,0],radius=7,z=3,aim=[0,0,0]),
       offsets={'cube_z':dict(object='Cube',axis=2)},ramps={},keys={},garment=None)
(out/'manifest.json').write_text(json.dumps(m))
(out/'queue.json').write_text('[{}]')
