import json,numpy as np,sys
a=[json.loads(l) for l in open(sys.argv[1])]
print(len(a),'samples')
for k in list(a[0]['mm']):
 rows=[r for r in a if (r['t']>=375 if k in ['Lthumb','Lback'] else (262<=r['t']<=285 if k=='brace' else True))]
 if not rows:continue
 lo,hi=[op(rows,key=lambda r:r['mm'][k]) for op in (min,max)]
 print(k,lo['t'],lo['mm'][k],hi['t'],hi['mm'][k])
 if k in ['case','glass','skinbed','seat','shirtbed','brace','table','stand']:
  t=[r['t'] for r in rows if r['mm'][k]<(-.2 if k in ('case','glass','stand','table') else -3)]
  groups=np.split(t,np.where(np.diff(t)>.51)[0]+1) if t else []
  if groups:print(' below',[(g[0].item(),g[-1].item()) for g in groups[:15]])
for n in ['wrist.L','wrist.R','foot.L','foot.R','lowerleg01.L','lowerleg01.R','head','lowerarm01.L','lowerarm01.R','root']:
 d=np.linalg.norm(np.diff([r[n] for r in a],axis=0),axis=1)
 print(n,a[np.argmax(d)]['t'],round(max(d)*1000,1))
for r in a:
 if r['t'] in [375,442,442.5,443,444,447,455,467]:print(r['t'],[r['mm'][k] for k in ['case','glass','Lthumb','Lback','Rindex']],r.get('L'),r.get('back'),r.get('R'),r['alarm'])
if len(a)==511:
 import pathlib
 by={r['t']:r for r in a}
 def mm(k,i=220,j=475):
  return [r['mm'][k] for r in a if i<=r['t']<=j]
 def ranges(k,i=220,j=475):
  v=mm(k,i,j);return [min(v),max(v)]
 holds=[r for r in a if r['t']>=375]
 mat=np.array([r['relMatrix'] for r in holds]);dx=mat-mat[0]
 delta=float(np.max(np.linalg.norm(dx[:,:3,3],axis=1))*1000)
 drot=float(np.max(abs(dx[:,:3,:3])))
 tri={k:[r['t'] for r in a if r['bvh'][k]] for k in a[0]['bvh']}
 taps=[r['t'] for r in a if abs(r['mm']['Rindex'])<=.02]
 result=dict(triangle_hit_times=tri,grip_front_mm=ranges('Lthumb',375),grip_back_mm=ranges('Lback',375),carry_drift_mm=delta,carry_rotation_matrix_max=drot,press=taps,target_xy_m=by[443]['R'][:2],rise_brace_mm=ranges('brace',262,285),support_floor_L=ranges('footL',330),support_floor_R=ranges('footR',330),lowest_mattress_bounds_mm={k:min(mm(k)) for k in ['seat','skinbed','shirtbed','sockbed']},gaze_axis_error_degrees=[round(r['face_to_phone'],2) for r in a if r['t'] in (371,410,443)],frames=len(a))
 check={'no_selected_triangle_overlap':not any(tri.values()),'clock':sorted(by)==list(np.arange(220,475.1,.5)),'carry':delta<.05 and drot<.0001 and all(r['carry']==int(r['t']>=375) for r in a),'pads':all(abs(v)<.10 for k in ('Lthumb','Lback') for v in mm(k,375)),'index':taps==list(np.arange(443,446.1,.5)) and by[442.5]['mm']['Rindex']>1,'switch':all(r['alarm']==(r['t']<443) for r in a),'floor':all(min(mm(k))>=0 and max(mm(k,330))<1 for k in ('footL','footR'))}
 result['checks']=check
 pathlib.Path('contact-summary.json').write_text(json.dumps(result,indent=2))
 print(check)
 if not all(check.values()):raise SystemExit('Motion evidence needs review. See contact-summary.json.')
