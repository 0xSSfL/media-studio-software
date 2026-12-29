import json, subprocess, hashlib, sys
from pathlib import Path
from PIL import Image, ImageDraw
import io
Q=Path('.')
result={}
for scene,expected,offset,frames in [(2,2098,2280,[0,77,132,218,319,335,375,376,420,535,607,651,783,1028,1102,1250,1290,1385,1520,1714,1888,1982,2097]),(3,728,4378,[0,34,60,101,102,125,170,230,304,410,486,491,510,540,570,584,612,656,690,727])]:
 if len(sys.argv)>1 and scene!=int(sys.argv[1]):continue
 f=Q/f'day/{scene}-0000.mp4'; trace=json.loads(f.with_suffix('.json').read_text())
 data=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_read_frames,pix_fmt,time_base,duration','-of','json',str(f)]))['streams'][0]
 assert int(data['nb_read_frames'])==expected and data['avg_frame_rate']=='24/1' and (data['width'],data['height'])==(1280,720)
 assert [r['f'] for r in trace]==list(range(expected))
 subprocess.run(['ffmpeg','-v','error','-threads','1','-i',str(f),'-f','null','-'],check=True)
 # Select actual decoded frames, not renderer previews.
 filt='select='+ '+'.join(f'eq(n\\,{fr})' for fr in frames)+',scale=426:240'
 raw=subprocess.check_output(['ffmpeg','-v','error','-threads','1','-i',str(f),'-vf',filt,'-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-threads','1','-'])
 assert len(raw)==426*240*3*len(frames)
 rows=(len(frames)+2)//3;o=Image.new('RGB',(1278,rows*263),(21,20,20));p=ImageDraw.Draw(o)
 for i,t in enumerate(frames):
  im=Image.frombytes('RGB',(426,240),raw[i*426*240*3:(i+1)*426*240*3]);x=(i%3)*426;y=(i//3)*263;o.paste(im,(x,y));p.text((x+5,y+243),f'local {t} | episode {(offset+t)/24:.2f}s | {trace[t].get("cue","")}', fill='white')
 o.save(f'decoded-scene-{scene}.jpg',quality=89)
 metrics={}
 for key in ('bike_grip_error','residual','other','rail_error'):
  vals=[r[key] for r in trace if isinstance(r.get(key),(float,int))]
  if vals:metrics[key]={'max_px':max(vals),'mean_px':sum(vals)/len(vals),'frames':len(vals)}
 result[str(scene)]={'global_frames':[offset,offset+expected],'frame_count':expected,'stream':data,'decode':'PASS','sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'visual_sample_frames':frames,'contact_metrics':metrics}
(Q/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
