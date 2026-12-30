from pathlib import Path
import numpy as np,subprocess as sp,json,hashlib
from PIL import Image,ImageDraw,ImageFont
from finish import read,ff,PATCH
from scipy.io import wavfile
R='out/Houma-EP01-S01-S06-R1c-HQ.mp4'
lengths=[2280,2098,728,2005,1119,1410]
receipt={}
expected=[]
for n,count in enumerate(lengths+[sum(lengths)],1):
 name='out/S0%d-R1%s.mp4'%(n,'b' if n==3 else 'c' if n==4 else '') if n<7 else R
 info=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,nb_frames,r_frame_rate,start_time,duration,sample_rate,width,height','-of','json',name]))['streams']
 assert int(info[0]['nb_frames'])==count and abs(float(info[1]['duration'])-count/24)<.001
 times=np.fromstring(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts_time','-of','csv=p=0',name]),sep='\n')
 timing=float(abs(times-np.arange(count)/24).max())
 assert timing<.001
 packets=[l.split(',')[-1].strip() for l in sp.check_output(ff+['-i',name,'-map','0:v','-threads','2','-f','framemd5','-']).decode().splitlines() if not l.startswith('#')]
 assert len(packets)==count
 if n<7:expected+=packets
 else:assert packets==expected
 receipt[name]=dict(streams=info,hash=hashlib.sha256(Path(name).read_bytes()).hexdigest(),max_timing_error=timing)
 print(name,'OK',flush=True)
Path('qa/delivery.json').write_text(json.dumps(receipt,indent=1))
tests=[(1,7.0),(1,65.96),(2,51.0),(2,68),(3,3.15),(3,12),(4,37.58),(4,57.54),(4,73.33),(5,16.5),(5,46.08),(6,2.25),(6,35.25),(6,45)]
for j in [0,7]:
 sheet=Image.new('RGB',(896,7*278),'#15151a')
 d=ImageDraw.Draw(sheet);font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
 for row,(n,t) in enumerate(tests[j:j+7]):
  f=round(t*24);q=f-118 if n==5 and f>=577 else f
  after=Image.frombytes('RGB',(1280,720),sp.check_output(ff+['-ss',str((sum(lengths[:n-1])+q)/24),'-i',R,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-']))
  for k,im in enumerate([read(n,f),after]):
   x=448*k;y=row*278
   d.text((x+10,y+3),f"S0{n}    {'Source' if not k else 'R1c'}    {(f if not k else q)/24:.2f} s",font=font,fill='#faf0dc')
   sheet.paste(im.resize((448,252),Image.Resampling.LANCZOS),(x,y+24))
 sheet.save('qa/comparison-%s.jpg'%j,quality=93)
