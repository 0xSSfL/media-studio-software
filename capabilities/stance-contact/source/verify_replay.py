import bpy,json,hashlib,math
import numpy as np
from pathlib import Path
P=Path(__file__).resolve().parents[1];s=bpy.context.scene;rig=next(o for o in s.objects if o.type=='ARMATURE');shoe=next(o for o in s.objects if o.type=='MESH' and 'shoe volume fitting' in o.name)
j=json.loads((P/'evidence/SOURCE-SHOE-TRACK.json').read_text());neutral=np.array(j['neutral']);groups={('L' if neutral[g,0].mean()>0 else 'R'):np.array(g) for g in j['groups']};result=json.loads((P/'evidence/CONTACT-RESULT.json').read_text())['frames']
original=bpy.data.actions['CMU_104_02_NeutralWalk_Houma_native_test'];new=bpy.data.actions['CMU_104_02_CONTACT_CORRECTION_60_107_OPTIN']
def eval_(act,f):
 rig.animation_data.action=act;s.frame_set(f);bpy.context.view_layer.update();o=shoe.evaluated_get(bpy.context.evaluated_depsgraph_get());m=o.to_mesh();a=np.array([tuple(o.matrix_world @ v.co) for v in m.vertices]);o.to_mesh_clear()
 return a,{b.name:np.array(b.matrix_basis) for b in rig.pose.bones},{b.name:np.array(b.head) for b in rig.pose.bones}
rows=[];max_basis=0;max_rootxy=0;max_original_error=0;max_replay_error=0;knee={}
changed=['root']+[part+s for part in ('upperleg01.','lowerleg01.','foot.') for s in 'LR']
for f in range(60,108):
 old,bo,ho=eval_(original,f);corrected,bn,hn=eval_(new,f)
 src=np.array(j['frames'][f-60]['coords']);max_original_error=max(max_original_error,float(np.max(np.abs(src-old))))
 max_basis=max(max_basis,max(float(np.max(np.abs(bo[k]-bn[k]))) for k in bo if k not in changed))
 max_rootxy=max(max_rootxy,float(np.linalg.norm(ho['root'][:2]-hn['root'][:2])))
 row={'f':f,'feet':{}}
 for side,g in groups.items():
  a=float(corrected[g,2].min());r=result[f-60]['feet'][side]['new_min_z'];max_replay_error=max(max_replay_error,abs(a-r))
  H=hn['upperleg01.'+side];K=hn['lowerleg01.'+side];A=hn['foot.'+side];u=(H-K);v=(A-K);angle=math.degrees(math.acos(np.clip(np.dot(u,v)/np.linalg.norm(u)/np.linalg.norm(v),-1,1)))
  row['feet'][side]={'old_min_z':float(old[g,2].min()),'new_min_z':a,'knee_deg':angle}
 rows.append(row)
report={'max_unchanged_local_basis_delta':max_basis,'max_root_xy_delta_m':max_rootxy,'max_original_mesh_replay_error_m':max_original_error,'max_corrected_sole_replay_error_m':max_replay_error,'frames':rows}
(P/'evidence/REPLAY-VERIFY.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='frames'},flush=True)
assert max_original_error<1e-5 and max_replay_error<1e-4 and max_basis<1e-5 and max_rootxy<1e-5
