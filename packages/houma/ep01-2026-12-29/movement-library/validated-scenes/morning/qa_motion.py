"""Verify actual returned IK ankle world coordinates vs authored planted paths."""
from pathlib import Path
import json,math,statistics
rows=[]
for p in Path('frames').glob('receipt-*.json'):rows+=json.loads(p.read_text())
rows.sort(key=lambda x:x['frame12']);assert len(rows)==1140
ranges=[('bedroom_to_door',35.3,38.1),('kitchen_entry',38.1,39.8),('table_departure',81.3,83.7),('farewell_short_approach',83.7,84.3),('projected_door_exit',92,95)]
summary={}
for name,a,b in ranges:
 rr=[r for r in rows if a<=r['frame12']/12<b and r.get('gait') and r.get('actual_ankles')]
 errors=[];planted_drift=[];target_drift=[];swing_error=[];prev={}
 for r in rr:
  g=r['gait'];ac=r['actual_ankles']
  for k in ['left','right']:
   target=tuple(g['feet'][k]);actual=tuple(ac[k]);err=math.dist(target,actual)
   if g['stance'][k]:
    errors.append(err)
    if k in prev and prev[k]['f']==r['frame12']-1 and prev[k]['stance']:
     td=math.dist(target,prev[k]['target'])
     if td<.005:
      target_drift.append(td);planted_drift.append(math.dist(actual,prev[k]['actual']))
   else:swing_error.append(err)
   prev[k]={'f':r['frame12'],'stance':g['stance'][k],'target':target,'actual':actual}
 def m(a):return {'n':len(a),'max_px':round(max(a,default=0),3),'median_px':round(statistics.median(a) if a else 0,3)}
 summary[name]={'drawings':len(rr),'stance_target_error':m(errors),'planted_target_drift':m(target_drift),'actual_consecutive_planted_drift':m(planted_drift),'swing_target_error':m(swing_error)}
Path('gait-actual-qa.json').write_text(json.dumps({'source':'Ilyas Rachid EP001 refined episode.py 144-157; stance foot holds, swing translates','rendered_frames':1140,'ranges':summary,'limitations':'Numerical projected 2D ankle evidence, not certification of natural biomechanical gait; actual image samples inspected.'},indent=2))
print(json.dumps(summary,indent=2))
