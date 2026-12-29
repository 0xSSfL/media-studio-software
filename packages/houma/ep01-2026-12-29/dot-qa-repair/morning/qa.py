from pathlib import Path
import json,math,statistics
rows=[]
for f in Path('frames').glob('receipt-*.json'):rows+=json.loads(f.read_text())
rows.sort(key=lambda x:x['frame12']);assert [x['frame12'] for x in rows]==list(range(237,1140))
def find(t):return min(rows,key=lambda r:abs(r['frame12']/12-t))
def summary(name,start,end):
 rr=[r for r in rows if start<=r['frame12']/12<end and r.get('gait')]
 error=[];drift=[];prev={};swing=[]
 for r in rr:
  actual=r.get('actual_ankles') or r.get('ankles');g=r['gait'];f=r['frame12']
  if not actual:continue
  for k in ['left','right']:
   target=tuple(g['feet'][k]);a=tuple(actual[k]);er=math.dist(a,target)
   if g['stance'][k]:
    error.append((er,f,k))
    if k in prev and prev[k][0]==f-1 and prev[k][3] and math.dist(target,prev[k][1])<.005:
     drift.append((math.dist(a,prev[k][2]),f,k))
   else:swing.append((er,f,k))
   prev[k]=(f,target,a,g['stance'][k])
 def stat(xx):return {'n':len(xx),'max_px':round(max((a for a,_,_ in xx),default=0),3),'median_px':round(statistics.median([a for a,_,_ in xx]) if xx else 0,3),'worst':sorted(xx,reverse=True)[:3]}
 return {'range':name,'stance_error':stat(error),'actual_stable_support_drift':stat(drift),'swing_error':stat(swing)}
gates=[summary('bedroom blue threshold',35.3,38.1),summary('kitchen arrival',38.1,39.8),summary('visible first departure steps',81.66,83.35),summary('doorway approach',83.35,84.3),summary('kitchen blue corridor',91.36,95)]
# Short path thresholds: actual coordinates are source-space authored landmarks.
hat=[find(t) for t in [20,24.8,25.25,25.42,26.0,26.17,26.83,26.9167,27.5,35.5,39]]
contacts=[find(t) for t in [39,60.99,61.55,62.66,62.75,63.58,65.25,75.78,78.82,79.0,79.08,79.8,80.17,81.17]]
out={'rendered_drawings':len(rows),'baseline_prefix_frames':474,'new_picture_frames':1806,'hat_witness':hat,'breakfast_witness':contacts,'gait':gates,'limitations':'Frame samples and actual returned coordinates only, not biomechanical or continuous audiovisual certification. Match-action insert intentionally omits part of room traverse.'}
Path('actual-qa.json').write_text(json.dumps(out,indent=2))
for g in gates:print(g)
