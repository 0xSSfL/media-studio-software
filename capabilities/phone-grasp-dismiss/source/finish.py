"""Conform only the 256 native camera frames. No interpolation or time stretching."""
import hashlib,subprocess,json,sys,time
from clean import denoise,Path,Image
out=Path("AMIN-WAKE-GRASP-DISMISS.mp4")
if out.exists():raise RuntimeError("Use a new directory")
folder=Path('clean');folder.mkdir(exist_ok=True)
started=time.monotonic()
for i in range(220,476):
 raw=Path('raw')/f'{i:04d}.png';p=folder/raw.name
 while True:
  try:
   with Image.open(raw) as im:
    assert im.size==(640,360);im.verify()
   break
  except (FileNotFoundError,OSError,SyntaxError,ValueError):
   if '--stream' not in sys.argv or time.monotonic()-started>1500:raise
   time.sleep(.5)
 if not p.exists():denoise(raw,p,2)
 with Image.open(p) as im:assert im.size==(640,360);im.verify()
 print('CLEAN',i,flush=True)
subprocess.run(['ffmpeg','-nostdin','-v','error','-framerate','24','-start_number','220','-i',str(folder/'%04d.png'),'-frames:v','256','-an','-c:v','libx264','-threads','4','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True)
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True)
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration','-of','json',str(out)]))
assert len(info['streams'])==1 and info['streams'][0]['nb_read_frames']=='256' and info['streams'][0]['r_frame_rate']=='24/1'
info['sha256']=hashlib.sha256(out.read_bytes()).hexdigest()
Path('video.json').write_text(json.dumps(info,indent=2));print(info)
