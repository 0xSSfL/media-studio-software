import sys,importlib,subprocess,json,time
from pathlib import Path
from PIL import Image,ImageDraw
from action_library import TRACE
root=Path(__file__).resolve().parent.parent;sc,a,b=map(int,sys.argv[1:4]);m=importlib.import_module(f's{sc:02}');out=root/'output';out.mkdir(exist_ok=True);name=f'S{sc:02}-PATCH-{a:05}-{b:05}';f=out/(name+'.mp4');p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','24','-i','-','-an','-c:v','libx264','-threads','1','-crf','18','-preset','fast','-pix_fmt','yuv420p',str(f)],stdin=subprocess.PIPE);rec=[]
for k in range(a,b):
 TRACE.clear();im,row=m.render(k);p.stdin.write(im.tobytes());rec.append({'f':k,**row,'gait':TRACE.copy()})
p.stdin.close();assert p.wait()==0;meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(f)]))['streams'][0];assert int(meta['nb_frames'])==b-a and meta['r_frame_rate']=='24/1';subprocess.run(['ffmpeg','-v','error','-i',str(f),'-f','null','-'],check=True);json.dump(rec,open(out/(name+'.json'),'w'),indent=2);print(name,'PASS',b-a,flush=True)
