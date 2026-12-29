import json,sys,time,subprocess
from pathlib import Path
sys.path.insert(0,'../astra-revision/day/source')
from action_library import TRACE
import importlib

sys.path.insert(0,'.')
sc,lo,hi=map(int,sys.argv[1:4]);m=importlib.import_module(f's{sc:02}')
file=f'day/{sc}-{lo:04d}'
t=time.perf_counter()
enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-video_size','1280x720','-framerate','24','-i','-','-an','-c:v','libx264','-profile:v','baseline','-level:v','3.1','-preset','veryfast','-crf','16','-threads','1','-g','48','-bf','0','-pix_fmt','yuv420p','-video_track_timescale','12288',file+'.part.mp4'],stdin=subprocess.PIPE)
rows=[]
for f in range(lo,hi):
 TRACE.clear();im,row=m.render(f);enc.stdin.write(im.tobytes());rows.append(dict(f=f,**row,gait=TRACE.copy()))
 if (f-lo)%100==0:print(f,time.perf_counter()-t,flush=True)
enc.stdin.close();assert enc.wait()==0
Path(file+'.json').write_text(json.dumps(rows));Path(file+'.part.mp4').rename(file+'.mp4');print('complete',hi-lo,time.perf_counter()-t)
