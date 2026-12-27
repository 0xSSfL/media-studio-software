from pathlib import Path
import bpy,json,hashlib
P=Path(__file__).resolve().parents[1];r=json.loads((P/'evidence/RESULT.json').read_text())
assert not bpy.app.online_access
o=bpy.data.objects[r['mesh_name']]
w=[sorted((g.group,float(g.weight)) for g in v.groups) for v in o.data.vertices]
digest=hashlib.sha256(json.dumps(w,separators=(',',':')).encode()).hexdigest()
path=Path(bpy.data.filepath)
if 'RESTORED' in path.name:assert digest==r['exact_weight_digest_before_after']
else:
 i=r['vertex'];g=o.vertex_groups[r['target_group']]
 assert abs(g.weight(i)-.25)<1e-6
 assert o.data.vertices[i].select
print('REOPEN VERIFIED',path.name,digest)
