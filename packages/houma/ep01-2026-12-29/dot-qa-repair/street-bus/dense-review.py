from PIL import Image,ImageDraw
import subprocess,math,sys
from pathlib import Path
for scene,n,off in [(2,2098,2280),(3,728,4378)]:
 if len(sys.argv)>1 and int(sys.argv[1])!=scene:continue
 q=Path(f'day/{scene}-0000.mp4');w,h=214,120
 # Actual decoded sequence at 0.5-second intervals. Independent visual timeline pages.
 raw=subprocess.check_output(['ffmpeg','-v','error','-threads','1','-i',str(q),'-vf',f'select=not(mod(n\\,12)),scale={w}:{h}','-vsync','0','-pix_fmt','rgb24','-threads','1','-f','rawvideo','-'])
 size=w*h*3;assert len(raw)%size==0
 samples=len(raw)//size
 for i in range(0,samples,60):
  N=min(samples-i,60);o=Image.new('RGB',(w*6,math.ceil(N/6)*(h+16)),(20,20,20));d=ImageDraw.Draw(o)
  for j in range(N):
   k=i+j;im=Image.frombytes('RGB',(w,h),raw[k*size:(k+1)*size]);xy=(j%6*w,j//6*(h+16));o.paste(im,xy);d.text((xy[0]+3,xy[1]+h),f'{(off+k*12)/24:.2f}s f{k*12}',fill='white')
  o.save(f'dense-scene{scene}-{i//60+1}.jpg',quality=87)
