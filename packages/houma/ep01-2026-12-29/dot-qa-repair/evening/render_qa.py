import subprocess,json,sys,os,hashlib
from pathlib import Path
base=Path(os.getenv('HOUMA_BASE_PICTURES','/workspace/scratch/f3eba998e26f/houma-ep01-production/CORRECTED/pictures'))
src=Path(os.getenv('HOUMA_ORIGINAL_OUTPUT','/workspace/scratch/f3eba998e26f/houma-ep01-production/evening-scenes/production/output'))
out=Path('output');sc=int(sys.argv[1]);ranges=json.load(open('ranges.json'))[str(sc)];N=json.load(open('timeline.json'))[str(sc)]['frames'];tag=f'scene-{sc:02}'
old=base/f'S{sc:02}.mp4' if sc!=9 else src/f'{tag}-picture.mp4'
for a,b in ranges:
 subprocess.run([sys.executable,'render_scene.py',str(sc),str(a),str(b)],check=True)
 p=out/(f'{tag}-picture.mp4' if a==0 and b==N else f'{tag}-patch-{a}-{b}.mp4')
 receipt=out/(f'{tag}-render-receipt.json' if a==0 and b==N else f'{tag}-patch-receipt.json')
 receipt.rename(out/f'{tag}-{a}-{b}-contact.json')
 if a==0 and b==N:
  p.rename(out/f'{tag}-patch-{a}-{b}.mp4')
final=out/f'S{sc:02}-QA-picture.mp4'
if ranges==[[0,N]]:
 (out/f'{tag}-patch-0-{N}.mp4').rename(final)
else:
 cmd=['ffmpeg','-v','error','-y','-threads','1','-i',str(old)];f=[];labels=[];prev=0
 for i,(a,b) in enumerate(ranges):
  if prev<a:
   name=f'orig{i}';f.append(f'[0:v]trim=start_frame={prev}:end_frame={a},setpts=PTS-STARTPTS[{name}]');labels.append(f'[{name}]')
  cmd+=['-threads','1','-i',str(out/f'{tag}-patch-{a}-{b}.mp4')]
  name=f'patch{i}';f.append(f'[{i+1}:v]setpts=PTS-STARTPTS[{name}]');labels.append(f'[{name}]');prev=b
 if prev<N:
  f.append(f'[0:v]trim=start_frame={prev}:end_frame={N},setpts=PTS-STARTPTS[tail]');labels.append('[tail]')
 f.append(''.join(labels)+f'concat=n={len(labels)}:v=1:a=0[v]')
 cmd+=['-filter_complex_threads','1','-filter_complex',';'.join(f),'-map','[v]','-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-r','24',str(final)]
 subprocess.run(cmd,check=True)
d=json.loads(subprocess.check_output(['ffprobe','-v','error','-threads','1','-count_frames','-show_entries','stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration','-of','json',str(final)]))
assert int(d['streams'][0]['nb_read_frames'])==N
subprocess.run(['ffmpeg','-v','error','-threads','1','-i',str(final),'-f','null','-'],check=True)
d.update(scene=sc,ranges=ranges,picture_sha=hashlib.sha256(final.read_bytes()).hexdigest(),baseline_sha=hashlib.sha256(old.read_bytes()).hexdigest(),decode_pass=True)
json.dump(d,open(out/f'S{sc:02}-QA-verification.json','w'),indent=2);print('VERIFIED',json.dumps(d),flush=True)
