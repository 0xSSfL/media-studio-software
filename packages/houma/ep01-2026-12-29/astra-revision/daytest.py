from PIL import Image
import sys,json,time
sys.path.insert(0,'day/source')
import s02,s03
out=Image.new('RGB',(4*280,5*158))
for i,f in enumerate([0,631,672,704,818,945,1154,1315,1420,1523,1811,2057,80,123,260,476,511,538,586,703]):
 start=time.monotonic()
 im,r=(s02 if i<12 else s03).render(f);out.paste(im.resize((280,158)),(280*(i%4),158*(i//4)));print(f,round(time.monotonic()-start,2),r)
out.save('day.jpg',quality=94)
