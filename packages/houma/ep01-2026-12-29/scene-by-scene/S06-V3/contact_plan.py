import sys,json
sys.path.insert(0,'source')
from s06 import *
# Same authored trajectories/anchors as final source. Event frames are
# calculated at planted-support transitions, then verified against native
# render TRACE receipts. No sound generated here.
rows=[]
def event(f,kind,x,actor=None,foot=None,gain=None,detail=None):
 q={'frame':f,'kind':kind,'pan':round(max(-1,min(1,x/640-1)),3)}
 if actor:q['actor']=actor
 if foot:q['foot']=foot
 if gain!=None:q['gain']=gain
 if detail:q['detail']=detail
 rows.append(q)
def path(n,a,b,start,end,cycle,flat=False,stride=.11,steady=False):
 last=None
 for f in range(a,b+1):
  if flat:
   x,ft=finite_walk(anchor,n,start[0],end[0],start[1],start[2],f/24,a/24,b/24,False,cycle,steady=steady);g,h=start[1:]
  else:x,g,h,ft=finite_depth_walk(anchor,n,start,end,f/24,a/24,b/24,False,cycle,stride=stride,steady=steady)
  if last is not None and getattr(ft,'support',None)!=last:
   k=ft.support;event(f,'step',ft[k][0],n,k,detail='planted support transition')
  last=ft.support
  if f==b:
   k=next(k for k in ft if k!=last);event(f,'step',ft[k][0],n,k,detail='final trailing foot contact')
path('amin',861,920,(948,491,425),(1195,437,335),1.06,stride=.15)
path('hamza',864,920,(680,510,427),(960,455,345),.94,stride=.15)
path('amin',947,964,(1195,437,335),(1140,475,380),1.01,stride=.15)
path('amin',964,1000,(600,565,385),(470,612,405),1.06,stride=.15)
path('amin',1028,1116,(470,612,405),(700,352,245),1.06,stride=.15,steady=True)
path('hamza',1070,1116,(960,455,345),(815,450,315),1.04,stride=.15,steady=True)
path('hamza',1116,1136,(700,425,315),(706,480,345),1.04,steady=True)
path('hamza',1136,1176,(706,480,345),(815,480,345),.98,True,steady=True)
path('amin',1336,1402,(522,579,390),(405,579,390),1.05,True)
event(942,'setdown',1085,detail='carton meets raised cabinet top y282')
event(1000,'cloth',330,detail='bag handle grasp')
event(1028,'cloth',401,detail='bag strap settled on shoulder')
event(1176,'door',751,detail='door closes on actual jamb')
# remove accidental duplicate same actor/foot contact at exact cut boundary
seen=set();out=[]
for q in sorted(rows,key=lambda q:(q['frame'],q['kind'],q.get('actor',''))):
 k=(q['frame'],q['kind'],q.get('actor'),q.get('foot'))
 if q['kind']=='step' and q['frame'] in (964,1116):continue
 if k not in seen:out.append(q);seen.add(k)
receipt={'frames':1410,'fps':24,'duration_seconds':58.75,'voice_shift_frames':186,'D084':[1180,1245],'D085':[1254,1324],'contacts':out,'status':'source-derived exact trajectory events; actual native TRACE confirmation follows'}
open('V3-CONTACT-EVENTS.json','w').write(json.dumps(receipt,indent=2))
print(json.dumps(receipt,indent=2))
