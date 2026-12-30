import sys,json,time,subprocess,hashlib
from pathlib import Path
sys.path.insert(0,'source');import s07
from action_library import TRACE
a,b=map(int,sys.argv[1:3]);name=f'output-render/hd-{a:04}-{b:04}';t=time.perf_counter()
p=subprocess.Popen(['ffmpeg','-v','error','-y','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-framerate','24','-i','-','-an','-c:v','libx264','-profile:v','baseline','-level:v','3.1','-preset','veryfast','-crf','16','-threads','1','-g','48','-bf','0','-pix_fmt','yuv420p','-video_track_timescale','12288',name+'.mp4'],stdin=subprocess.PIPE)
rows=[];raw={}
for f in range(a,b):
 TRACE.clear();im,r=s07.render(f);data=im.tobytes();p.stdin.write(data);raw[f]=hashlib.sha256(data).hexdigest();rows.append({'f':f,**r,'gait':TRACE.copy()})
 if (f-a)%60==0:print(f,round(time.perf_counter()-t,2),flush=True)
p.stdin.close();assert p.wait()==0
Path(name+'.json').write_text(json.dumps({'elapsed':time.perf_counter()-t,'frames':b-a,'raw_sha256':raw,'records':rows},indent=2))
