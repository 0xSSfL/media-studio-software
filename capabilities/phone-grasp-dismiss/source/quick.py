"""Motion witness for this shot. Run against a freshly opened, unmodified output."""
import sys,hashlib,struct
sys.path.insert(0,'.')
from common import *
from pathlib import Path
fast([skin,screen,label,*socks])
fset(220)
ev=skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
gn={j:v.name for j,v in enumerate(ev.vertex_groups)}
group=[gn[max(v.groups,key=lambda g:g.weight).group] if v.groups else '' for v in ev.data.vertices]
def mask(pre,suffix):return np.where([v.startswith(pre) and v.endswith(suffix) for v in group])[0]
def near(v,side=1):
 z=v[(abs(v[:,0])<.033)&(abs(v[:,1])<.0695),2]
 return round(float((z.min()-.01625 if side==1 else .002-z.max())*1000),4) if len(z) else None
rows=[]
for t in (220,240,267,285,308,320,330,335,343,353,368,374,375,383.5,395,411,428,440,442,442.5,443,444,446,447,453,465,475):
 fset(t);v=xyz(skin,phone.matrix_world)
 item={'f':t,'cam':s.camera.name,'alarm':not label.hide_render,'carry':phone.constraints[0].influence,'prop':fmt(phone.matrix_world.translation),'index':near(v[mask('finger2-','.R')]),'thumb':near(v[mask('finger1-','.L')]),'back':near(v[mask('finger3-','.L')],-1),'sole':[round(float(xyz(o)[:,2].min()*1000),3) for o in socks]}
 item['pose']=hashlib.sha256(b''.join(struct.pack('<16f',*np.array(b.matrix).flatten()) for b in B)).hexdigest()
 assert item['alarm']==(t<443) and item['carry']==int(t>=375),item
 if t>=375:assert all(-.05<x<.1 for x in [item['thumb'],item['back']]),item
 if 443<=t<=446:assert abs(item['index'])<.02,item
 if t==442.5:assert item['index']>1,item
 if t>=330:assert all(0<=x<=1 for x in item['sole']),item
 rows.append(item)
Path('quick.json').write_text(json.dumps(rows,indent=1))
print('REOPEN WITNESSES OK',len(rows))
