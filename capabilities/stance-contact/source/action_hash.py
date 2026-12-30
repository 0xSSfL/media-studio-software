import bpy,json,hashlib
from pathlib import Path
p=Path(__file__).resolve().parents[1]
a=bpy.data.actions['CMU_104_02_NeutralWalk_Houma_native_test']
ar=[(f.data_path,f.array_index,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in f.keyframe_points]) for f in a.fcurves]
h=hashlib.sha256(json.dumps(ar,separators=(',',':')).encode()).hexdigest()
print('ORIGINAL ACTION hash',h,'fcurves',len(ar),'file',Path(bpy.data.filepath).name,flush=True)
