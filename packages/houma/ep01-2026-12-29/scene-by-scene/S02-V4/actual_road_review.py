import sys,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
src=Path(sys.argv[1]);old=Path(sys.argv[2]);fs=sorted(set(range(0,2098,48))|{319,375,376,592,631,632,640,648,653,660,668,672,676,684,690,696,699,700,720,740,783,864,888,1032,1056,1080,1176,1292,1340,1350,1365,1376,1416,1584,1680,1848,2048,2064,2097})
def extract(src,fs,d):
 d.mkdir(exist_ok=True)
 sel='+'.join(f'eq(n\\,{f})' for f in fs)
 subprocess.run(['ffmpeg','-v','error','-y','-threads','1','-i',str(src),'-vf','select='+sel,'-vsync','vfr','-q:v','2',str(d/'%03d.jpg')],check=True)
 ps=sorted(d.glob('[0-9][0-9][0-9].jpg'));assert len(ps)==len(fs),(len(ps),len(fs))
 for p,f in zip(ps,fs):p.rename(p.with_name(f'f{f:04}.jpg'))
d=Path('actual-final');extract(src,fs,d)
for k in range(0,len(fs),16):
 sub=fs[k:k+16];c=Image.new('RGB',(1280,180*((len(sub)+3)//4)));a=ImageDraw.Draw(c)
 for i,f in enumerate(sub):
  im=Image.open(d/f'f{f:04}.jpg');im.thumbnail((320,180));x=i%4*320;y=i//4*180;c.paste(im,(x,y));a.text((x+4,y+4),f'{f} {f/24:.2f}s',fill='white',stroke_width=1,stroke_fill='black')
 c.save(f'ACTUAL-ROAD-CONTACT-{k//16+1}.jpg',quality=93)
old_d=Path('actual-old');comp=[653,672,696,720,1350,2097];extract(old,comp,old_d)
for f in comp:
 a=Image.open(old_d/f'f{f:04}.jpg');b=Image.open(d/f'f{f:04}.jpg')
 c=Image.new('RGB',(1280,410),'#222222');dr=ImageDraw.Draw(c)
 for x,im,label in [(0,a,'V3 actual (raised sidewalk)'),(640,b,'V4 actual (paved road beside curb)')]:
  im.thumbnail((640,360));c.paste(im,(x,25));dr.text((x+5,5),label,fill='white')
 c.save(f'ACTUAL-ROAD-BEFORE-AFTER-{f}.jpg',quality=95)
print('decoded review frames',len(fs))
