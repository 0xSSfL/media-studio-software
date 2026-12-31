#!/usr/bin/env python3
"""Score frozen clipper candidates vs independent reference. No ground truth invented here.
Input JSON: {candidates:[{id,start,end,rank,selected}], reference:[{id,start,end}],
random_windows:[{start,end,gem:bool|null}], cpu_seconds:float}
Match = IoU>=0.3 or overlap>=50% of reference (greedy by rank)."""
import json,math,sys
def ov(a,b): return max(0.0,min(a['end'],b['end'])-max(a['start'],b['start']))
def iou(a,b):
 o=ov(a,b); u=(a['end']-a['start'])+(b['end']-b['start'])-o
 return o/u if u>0 else 0
def _validate_windows(rows, name, require_ids=True):
 if not isinstance(rows,list): raise ValueError(f"{name} must be an array")
 seen=set()
 for row in rows:
  if not isinstance(row,dict): raise ValueError(f"{name} window must be an object")
  a,b=row.get('start'),row.get('end')
  if type(a) not in (int,float) or type(b) not in (int,float) or not math.isfinite(a) or not math.isfinite(b) or a<0 or b<=a:
   raise ValueError(f"{name} windows require finite non-negative start and end > start")
  if require_ids:
   id_=row.get('id')
   if not isinstance(id_,str) or not id_ or id_ in seen: raise ValueError(f"{name} IDs must be unique non-empty strings")
   seen.add(id_)
def score(d):
 for n in ('candidates','reference','random_windows'):
  _validate_windows(d.get(n,[]),n,require_ids=n!='random_windows')
 cands=sorted([c for c in d.get('candidates',[]) if c.get('selected')],key=lambda c:c.get('rank',999))
 refs=list(d.get('reference',[])); used=set(); hits=[]; fps=[]
 for c in cands:
  best=None;bestv=0
  for i,r in enumerate(refs):
   if i in used: continue
   v=iou(c,r)
   if (v>=0.3 or ov(c,r)>=0.5*(r['end']-r['start'])) and v>bestv: best,bestv=i,v
  if best is None: fps.append(c['id'])
  else:
   used.add(best); r=refs[best]
   hits.append({'candidate':c['id'],'reference':r['id'],'iou':round(bestv,3),
    'start_err_s':round(c['start']-r['start'],2),'end_err_s':round(c['end']-r['end'],2)})
 missed=[refs[i]['id'] for i in range(len(refs)) if i not in used]
 def pk(k):
  top=cands[:k]; return round(sum(1 for h in hits if h['candidate'] in {c['id'] for c in top})/k,3) if k else None
 rw=d.get('random_windows',[]); judged=[w for w in rw if w.get('gem') is not None]
 return {'selected':len(cands),'reference':len(refs),'hits':hits,'false_positives':fps,
  'missed_gems':missed,'precision_at_5':pk(5),'precision_at_10':pk(10),
  'recall':round(len(hits)/len(refs),3) if refs else None,
  'random_windows_judged':len(judged),'random_gem_rate':round(sum(w['gem'] for w in judged)/len(judged),3) if judged else None,
  'cpu_seconds':d.get('cpu_seconds')}
if __name__=='__main__':
 print(json.dumps(score(json.load(open(sys.argv[1]))),indent=2,ensure_ascii=False))
