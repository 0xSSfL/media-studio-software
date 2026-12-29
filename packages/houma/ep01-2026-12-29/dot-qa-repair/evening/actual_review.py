from PIL import Image,ImageDraw
from pathlib import Path
import subprocess,io,json,sys
scene=int(sys.argv[1]); data={8:[30,32.5,34,36,37.5,40,43],9:[7.5,15,35,48,60,65,72,89.5],10:[0,0.75,1.1,1.4,1.75,2.1,2.5,13,19,30,78,82,87,119.75],11:[0,.2,.38,1.4,2.5,3.4,7,12,19,65.5,68]}[scene]
base=Path('/workspace/scratch/f3eba998e26f/houma-ep01-production/CORRECTED/pictures')
src=Path('/workspace/scratch/f3eba998e26f/houma-ep01-production/evening-scenes/production/output')
old=base/f'S{scene:02}.mp4' if scene!=9 else src/f'scene-{scene:02}-picture.mp4'
new=Path(f'output/S{scene:02}-QA-final-picture.mp4' if scene==10 else f'output/S{scene:02}-QA-picture.mp4')
sheet=Image.new('RGB',(1280,384*len(data)),(20,20,20));d=ImageDraw.Draw(sheet)
for j,t in enumerate(data):
 for i,f in enumerate((old,new)):
  raw=subprocess.check_output(['ffmpeg','-v','error','-threads','1','-ss',str(t),'-i',str(f),'-frames:v','1','-vf','scale=640:360','-f','image2pipe','-vcodec','png','-threads','1','-'])
  im=Image.open(io.BytesIO(raw));sheet.paste(im,(i*640,j*384+24));d.text((i*640+8,j*384+4),f'{"CURRENT" if i==0 else "REVISED"}  S{scene:02}  {t:06.2f}s',fill='white')
sheet.save(f'actual-S{scene:02}-comparison.jpg',quality=88)
