import arrival,subprocess,json,math,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent.parent;f=root/'S03-Arrival-00656-00728.mp4'
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','24','-i','-','-an','-c:v','libx264','-threads','2','-crf','17','-preset','fast','-pix_fmt','yuv420p',str(f)],stdin=subprocess.PIPE);rows=[]
for i in range(656,728):
 im,r=arrival.render(i);p.stdin.write(im.tobytes());r['foot_error_px']=max(math.dist(r['amin_targets'][k],r['amin_ankles'][k])for k in r['amin_targets']);r['crossed_feet']=r['amin_ankles']['left'][0]>r['amin_ankles']['right'][0];rows.append(r)
p.stdin.close();assert p.wait()==0
meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_packets','-show_streams','-select_streams','v:0','-of','json',str(f)]));pts=sorted(int(x['pts']) for x in meta['packets']);assert len(pts)==72 and pts==[512*i for i in range(72)]
subprocess.run(['ffmpeg','-v','error','-i',str(f),'-f','null','-'],check=True)
json.dump(rows,open(root/'frame-receipts.json','w'),indent=2)
summary={'scene':3,'local':[656,728],'global':[5034,5106],'frames':72,'fps':24,'resolution':[1280,720],'native_render':'2x characters/shadows then one Lanczos downsample; original 1280x720 authorized background plate; not upscaled prior video','decode':'PASS','packet_pts':'exact','picture_only':True,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'max_foot_error_px':max(x['foot_error_px'] for x in rows),'crossed_foot_checks':sum(x['crossed_feet']for x in rows),'last_pose':rows[-1],'no_audio_changes':True}
json.dump(summary,open(root/'PATCH-MANIFEST.json','w'),indent=2);print(summary,flush=True)
