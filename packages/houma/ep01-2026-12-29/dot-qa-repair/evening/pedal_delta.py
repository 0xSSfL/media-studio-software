import subprocess,sys,json,hashlib
from pathlib import Path
out=Path('output');old=out/'S10-QA-picture.mp4';new=out/'S10-QA-final-picture.mp4';ranges=[(340,430),(1195,1260)];N=2880
for a,b in ranges:
 subprocess.run([sys.executable,'render_scene.py','10',str(a),str(b)],check=True)
 (out/'scene-10-patch-receipt.json').rename(out/f'scene-10-{a}-{b}-contact.json')
cmd=['ffmpeg','-v','error','-y','-threads','1','-i',str(old)];ff=[];labels=[];prev=0
for i,(a,b) in enumerate(ranges):
 cmd+=['-threads','1','-i',str(out/f'scene-10-patch-{a}-{b}.mp4')]
 ff += [f'[0:v]trim=start_frame={prev}:end_frame={a},setpts=PTS-STARTPTS[o{i}]',f'[{i+1}:v]setpts=PTS-STARTPTS[p{i}]']
 labels += [f'[o{i}]',f'[p{i}]'];prev=b
ff += [f'[0:v]trim=start_frame={prev}:end_frame={N},setpts=PTS-STARTPTS[ot]', ''.join(labels)+'[ot]concat=n=5:v=1:a=0[v]']
cmd+=['-filter_complex_threads','1','-filter_complex',';'.join(ff),'-map','[v]','-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-r','24',str(new)]
subprocess.run(cmd,check=True)
d=json.loads(subprocess.check_output(['ffprobe','-v','error','-threads','1','-count_frames','-show_entries','stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration','-of','json',str(new)]))
assert int(d['streams'][0]['nb_read_frames'])==N
subprocess.run(['ffmpeg','-v','error','-threads','1','-i',str(new),'-f','null','-'],check=True)
d.update(scene=10,ranges=ranges,base_sha=hashlib.sha256(old.read_bytes()).hexdigest(),picture_sha=hashlib.sha256(new.read_bytes()).hexdigest(),decode_pass=True)
json.dump(d,open(out/'S10-QA-pedal-delta-verification.json','w'),indent=2);print('VERIFIED',json.dumps(d),flush=True)
