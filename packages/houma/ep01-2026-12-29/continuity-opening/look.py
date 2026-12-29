import sys,json,time
import morning as a
from PIL import Image,ImageDraw
name=sys.argv[1];seq=[float(z) for z in sys.argv[2:]];c=4 if len(seq)>12 else 3
w=288 if c==4 else 362;h=round(w*9/16)
out=Image.new('RGB',(w*c,((len(seq)+c-1)//c)*(h+16)))
rows=[]
for i,t in enumerate(seq):
 f=round(t*12);im,r=a.render(f);rows.append([f,r]);im.thumbnail((w,h));p=(w*(i%c),(h+16)*(i//c));out.paste(im,p);ImageDraw.Draw(out).text((p[0]+3,p[1]+h),str(round(f/12,2)),fill='white')
out.save(name+'.jpg',quality=94)
open(name+'.json','w').write(json.dumps(rows))
