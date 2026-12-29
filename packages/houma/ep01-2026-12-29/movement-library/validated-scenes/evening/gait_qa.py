# Reproducible target and actual IK residual QA, not perceived walking quality.
import sys
sys.path.insert(0,'.')
import scene_director as D, math,json,numpy as np
from PIL import Image
cases=[('amin-return', 'amin',760,490,645,465,True),('amin-invitation','amin',190,390,650,475,False),('child-mentor','taher',141,189,642,500,False),('coach-first','amin',226,336,650,475,False),('hassan-arrive','hassan',-130,130,650,420,False),('coach-witness','amin',576,1550,650,475,False)]
rows=[]
for label,n,x0,x1,g,h,flip in cases:
 actual=[];prev=None;maxslide=0;maxerr=0;target_slide=0;samples=0;planted=0;both=0
 for j in range(81):
  x=D.lerp(x0,x1,D.smooth(j/80));p=D.Pose();p=D.walk_pose(p,n,x0,x1,x,g,h,flip)
  a=D.C.P.draw_actor(Image.new('RGBA',(1280,720)),n,x,g,h,p,flip)['ankles']
  for side,v in p.feet.items():
   maxerr=max(maxerr,math.dist(v,a[side]));samples+=1
   if prev:
    old_v,old_a=prev[side]
    # A stationary target in consecutive frames marks a stance window.
    if math.dist(v,old_v)<1.e-7:
     planted+=1;maxslide=max(maxslide,math.dist(a[side],old_a));target_slide=max(target_slide,math.dist(v,old_v))
  if prev and all(math.dist(p.feet[k],prev[k][0])>1e-7 for k in p.feet):both+=1
  prev={k:(p.feet[k],a[k]) for k in p.feet}
 rows.append(dict(case=label,samples=samples,planted_transitions=planted,max_stance_target_slip_px=target_slide,max_actual_stance_slip_px=maxslide,max_ik_residual_px=maxerr,both_feet_changed_transitions=both))
print(json.dumps(rows,indent=2));json.dump(rows,open('repair/gait-qa.json','w'),indent=2)
