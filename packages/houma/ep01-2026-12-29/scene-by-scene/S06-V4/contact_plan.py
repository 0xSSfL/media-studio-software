import sys,json
sys.path.insert(0,'source')
from s06 import *
from doorway_direction import composed_path,directional_path,narrow_anchor
old=json.load(open('baseline/V3-CONTACT-EVENTS.json'))
ev=[q for q in old['contacts'] if not (q['kind']=='step' and ((1028<=q['frame']<1116) or q['frame']>=1324))]
def record(n,a,b,fn):
 last=None
 for f in range(a,b+1):
  x,g,h,ft=fn(f/24)
  if last is not None and ft.support!=last and f<b:
   k=ft.support;ev.append({'frame':f,'kind':'step','actor':n,'foot':k,'pan':round(ft[k][0]/640-1,3),'detail':'planted directional support transition'})
  last=ft.support
  if f==b and f!=1116:
   k=next(k for k in ft if k!=last);ev.append({'frame':f,'kind':'step','actor':n,'foot':k,'pan':round(ft[k][0]/640-1,3),'detail':'final trailing contact'})
record('amin',EXIT0,1071,lambda t:directional_path('amin',(470,612,405),(607,478,310),t,EXIT0/24,1071/24))
record('amin',1071,EXIT1,lambda t:directional_path('amin',(607,478,310),(711,404,255),t,1071/24,EXIT1/24))
record('hamza',HAMZA_WALK0,HAMZA_WALK1,lambda t:finite_depth_walk(anchor,'hamza',(960,455,345),(856,450,315),t,HAMZA_WALK0/24,HAMZA_WALK1/24,False,1.04,stride=.15,steady=True))
record('amin',DEPART0,DEPART1,lambda t:directional_path('amin',(522,579,390),(642,650,406),t,DEPART0/24,DEPART1/24,.105))
old['contacts']=sorted(ev,key=lambda q:(q['frame'],q['kind'],q.get('actor','')))
old['status']='V4 exact new doorway and departure route; other source contact events preserved; actual native TRACE verification follows'
open('V4-CONTACT-EVENTS.json','w').write(json.dumps(old,indent=2))
