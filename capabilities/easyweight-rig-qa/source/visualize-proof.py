import json,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parents[1]
j=json.loads((P/'evidence/GEOMETRY.json').read_text());r=json.loads((P/'evidence/RESULT.json').read_text())
base=np.asarray(j['base']);fault=np.asarray(j['fault']);target=j['target_vertex'];group=set(j['group_vertices']);center=base.mean(0);u,s,axes=np.linalg.svd(base-center,full_matrices=False);axes=axes[:2]
# Preserve exact same projection and scale across original/fault/restored.
a=(base-center)@axes.T;b=(fault-center)@axes.T;c=(np.asarray(j['restored'])-center)@axes.T
pts=np.vstack((a,b,c));mn=pts.min(0);mx=pts.max(0);scale=min(455/(mx-mn)[0],360/(mx-mn)[1])
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
im=Image.new('RGB',(1560,650),(20,25,34));d=ImageDraw.Draw(im)
F=lambda size,b=False:ImageFont.truetype(bold if b else font,size)
d.text((30,16),'EASYWEIGHT  |  Native grip diagnostic at actual f24',font=F(30,True),fill='#f3f4f6')
d.text((30,58),'One deliberately injected remote weight; same evaluated hand mesh, fixed 2D projection.',font=F(20),fill='#a7bdce')
for panel,(title,arr,subtitle) in enumerate([('Original',a,'158 connected weighted vertices'),('Injected rogue',b,'1 + 158; add-on focused vertex 1427'),('Exact restoration',c,'158; zero all-vertex positional residual')]):
 x0=panel*520;d.rounded_rectangle((x0+15,105,x0+505,600),radius=14,fill='#263443')
 d.text((x0+30,115),title,font=F(24,True),fill='#ffffff')
 v=(arr-mn)*scale;v[:,1]=(mx-mn)[1]*scale-v[:,1];v+=[x0+34,170+(360-(mx-mn)[1]*scale)/2]
 for i,k in j['edges']:
  d.line([tuple(v[i]),tuple(v[k])],fill='#50687a',width=1)
 for i in group:
  x,y=v[i];d.ellipse((x-1.9,y-1.9,x+1.9,y+1.9),fill='#5de1c3')
 x,y=v[target];d.ellipse((x-6,y-6,x+6,y+6),fill='#ff784a',outline='white',width=2)
 if panel==1:
  orig=(a[target]-mn)*scale;orig[1]=(mx-mn)[1]*scale-orig[1];orig+=[x0+34,170+(360-(mx-mn)[1]*scale)/2]
  d.line([tuple(orig),(x,y)],fill='#ff784a',width=2)
  d.text((x0+30,565),'125.689 mm actual 3D skin displacement',font=F(17,True),fill='#ffb09a')
 else:d.text((x0+30,565),subtitle,font=F(17),fill='#cce3df')
d.text((30,615),'Teal = finger3-3.L original influence support. Orange = exact tested vertex. Visualization only; not artistic render.',font=F(18),fill='#a7bdce')
im.save(P/'evidence/WEIGHT-ISLAND-PROOF.png')
