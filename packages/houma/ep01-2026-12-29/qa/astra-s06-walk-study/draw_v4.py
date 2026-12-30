from pavement import *
from time import monotonic
import subprocess,os
start,end=map(int,sys.argv[1:]);tag='right'+str(start)
cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-framerate','24','-i','-','-c:v','libx264','-bf','0','-threads','1','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-an',tag+'.mp4']
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
t=monotonic()
for f in range(start,end):p.stdin.write(render(f).tobytes())
p.stdin.close();assert not p.wait()
Path(tag+'.json').write_text(json.dumps(rows))
print(start,end,len(rows),max(x['err'] for x in rows),round(monotonic()-t,3))
