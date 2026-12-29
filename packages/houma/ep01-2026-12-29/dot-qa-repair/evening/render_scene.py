import scene_director as D
from pathlib import Path
import sys,time,subprocess,json,math
from PIL import Image
sc=int(sys.argv[1]);N=D.timeline[str(sc)]['frames'];o=Path('output');start_f,end_f=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (0,N); patch=(start_f!=0 or end_f!=N);p=o/(f'scene-{sc:02}-patch-{start_f}-{end_f}.mp4' if patch else f'scene-{sc:02}-picture.mp4')
start=time.monotonic();rows=[]
proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-threads','1','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','24','-i','-','-an','-c:v','libx264','-threads','2','-preset','ultrafast','-crf','19','-pix_fmt','yuv420p',str(p)],stdin=subprocess.PIPE)
try:
 for f in range(start_f,end_f):
  im,dat=D.render(sc,f/24)
  proc.stdin.write(im.tobytes())
  if dat:
   rr=dat.get('rr');cr=dat.get('cr');b=dat.get('b');
   rows.append({'frame':f,'travel':dat['travel'],'theta':dat['theta'],'support':dat['support'],'rider_x':dat['rider'][0],'coach_x':dat['coach'][0],
      'near_error':None if not rr else math.dist(rr['ankles']['left'],dat['near_target']),
      'far_error':None if not rr else math.dist(rr['ankles']['right'],dat['far_target']),
      'grip_error':None if not rr else math.dist(rr['grips']['right'],b['grip']),
      'rack_error':None if not cr or not dat['support'] else math.dist(cr['grips']['right'],b['rack'])})
  if f%120==0: print(sc,f,N,round(time.monotonic()-start,2),flush=True)
finally:
 proc.stdin.close()
 if proc.wait():raise RuntimeError('encoder failed')
json.dump({'scene':sc,'frames':end_f-start_f,'start_frame':start_f,'end_frame':end_f,'runtime':time.monotonic()-start,'contact_samples':rows},open(o/(f'scene-{sc:02}-patch-receipt.json' if patch else f'scene-{sc:02}-render-receipt.json'),'w'))
print('COMPLETE',sc,N,time.monotonic()-start,flush=True)
