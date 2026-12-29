from pathlib import Path
import subprocess as sp, hashlib,json
def cut(src,name,a,b):
 p=Path(name)
 sp.run(['ffmpeg','-nostdin','-v','error','-y','-threads','2','-i',src,'-map','0:v:0','-an','-vf',f'trim=start_frame={a}:end_frame={b},setpts=N/(24*TB),fps=24,format=yuv420p,setsar=1','-r','24','-fps_mode','cfr','-frames:v',str(b-a),'-c:v','libx264','-profile:v','baseline','-level:v','3.1','-bf','0','-g','48','-crf','15','-preset','veryfast','-threads','2','-video_track_timescale','12288',str(p)],check=True)
 r=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_packets','-show_entries','packet=pts,dts,duration','-of','json',str(p)]))['packets']
 assert len(r)==b-a and all(int(x['pts'])==i*512 and int(x['dts'])==i*512 and int(x['duration'])==512 for i,x in enumerate(r)),p
 return hashlib.sha256(p.read_bytes()).hexdigest()
a='../evening/output/S10-QA-final-picture.mp4';b='../evening/output/S11-QA-picture.mp4'
fixes={name:cut(src,name,start,end) for src,name,start,end in [(a,'S10-first-1872.mp4',0,1872),(a,'S10-final-11.mp4',2869,2880),(b,'S11-first-528.mp4',0,528)]}
r=json.loads(Path('patches.json').read_text())
for p in r:
 if p['file'] in fixes:p['sha256']=fixes[p['file']]
Path('patches.json').write_text(json.dumps(r,indent=2));print(fixes)
# conform.py already contains exact-frame normalizer; do not mutate it.
