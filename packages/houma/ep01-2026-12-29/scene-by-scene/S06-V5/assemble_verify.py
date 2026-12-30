from pathlib import Path
from PIL import Image,ImageDraw
import json,hashlib,subprocess,math
n=1410;old=Path('baseline/Houma-S06-End-of-Work-V4-Picture.mp4');final=Path('Houma-S06-End-of-Work-V5-Picture.mp4');study=Path('astra-reference/S06-pavement-study.mp4')
def run(args):subprocess.run(args,check=True)
def probe(p,*a):return json.loads(subprocess.check_output(['ffprobe','-v','error',*a,'-of','json',str(p)]))
def pk(p):return [q['data_hash'] for q in probe(p,'-select_streams','v:0','-show_packets','-show_data_hash','sha256','-show_entries','packet=data_hash')['packets']]
def md(p):
 raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-threads','1','-i',str(p),'-map','0:v:0','-f','framemd5','-'])
 return [l.split(b',')[-1].strip().decode() for l in raw.splitlines() if not l.startswith(b'#')]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
prefix=Path('output-render/retained-0000-1296.mp4')
run(['ffmpeg','-v','error','-xerror','-y','-i',str(old),'-frames:v','1296','-an','-c:v','copy','-video_track_timescale','12288',str(prefix)])
parts=[prefix,Path('output-render/hd-1296-1410.mp4')]
Path('concat-final.txt').write_text(''.join(f"file '{p}'\n" for p in parts))
run(['ffmpeg','-v','error','-xerror','-y','-f','concat','-auto_convert','0','-safe','0','-i','concat-final.txt','-c','copy','-video_track_timescale','12288','-movflags','+faststart',str(final)])
v=probe(final,'-count_frames','-show_streams')['streams'][0]
assert int(v['nb_read_frames'])==n and v['avg_frame_rate']=='24/1' and v['time_base']=='1/12288' and int(v['duration_ts'])==n*512 and (v['width'],v['height'])==(1280,720)
pt=probe(final,'-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration')['packets']
assert len(pt)==n and all(int(q['pts'])==i*512 and int(q['duration'])==512 for i,q in enumerate(pt))
run(['ffmpeg','-v','error','-xerror','-threads','1','-i',str(final),'-f','null','-'])
pp=pk(final);ff=md(final);op=pk(old);of=md(old)
assert pp==sum((pk(z) for z in parts),[]) and ff==sum((md(z) for z in parts),[])
assert pp[:1296]==op[:1296] and ff[:1296]==of[:1296]
# Check every frame of the isolated producer's exact pose receipt against
# our source render, not just corresponding representative images.
new=json.load(open('output-render/hd-1296-1410.json'));orig=json.load(open('astra-reference/right1324.json'))
assert new['records']==orig,('Astra exact source trajectory divergence',len(new['records']),len(orig))
# The encoder used for the study differs from the master codec; visually
# compare corresponding actual decoded frames independently on the shared span.
stats=Path('study-ssim.txt')
cmd=['ffmpeg','-v','info','-threads','1','-i',str(final),'-i',str(study),'-filter_complex',f'[0:v]trim=start_frame=1325:end_frame=1410,setpts=PTS-STARTPTS[a];[1:v]trim=start_frame=35:end_frame=120,setpts=PTS-STARTPTS[b];[a][b]ssim=stats_file={stats}','-an','-f','null','-']
r=subprocess.run(cmd,capture_output=True,text=True,check=True);assert stats.exists()
ssim=[float(l.split('All:')[1].split()[0]) for l in stats.read_text().splitlines()];assert len(ssim)==85
# Raw-frame source exactness of the bridge: no artistic changes before f1325.
# Compare independently against original native V4 source in separate process.
rawbridge=json.load(open('V4-BRIDGE-RAW.json'));assert all(new['raw_sha256'][k]==h for k,h in rawbridge.items())
samples=sorted(set(range(0,n,24))|set(range(1296,1410,3))|{1295,1324,1325,1336,1355,1369,1384,1402,1409})
for f in samples:
 run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(final),'-frames:v','1','-threads','1','-y',f'actual/{f:04}.png'])
for i in range(0,len(samples),12):
 sheet=Image.new('RGB',(1278,1040),'#101010');d=ImageDraw.Draw(sheet)
 for j,f in enumerate(samples[i:i+12]):
  x=j%3*426;y=j//3*260;im=Image.open(f'actual/{f:04}.png');sheet.paste(im.resize((426,240),Image.Resampling.LANCZOS),(x,y));d.text((x+4,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
 sheet.save(f'ACTUAL-S06-V5-{i//12+1:02}.jpg',quality=93)
fs=[1296,1324,1325,1336,1344,1355,1369,1384,1402,1409]
sheet=Image.new('RGB',(1278,4*260),'#101010');d=ImageDraw.Draw(sheet)
for j,f in enumerate(fs):
 p=Path(f'actual/{f:04}.png')
 if not p.exists():run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(final),'-frames:v','1','-threads','1','-y',str(p)])
 x=j%3*426;y=j//3*260;sheet.paste(Image.open(p).resize((426,240),Image.Resampling.LANCZOS),(x,y));d.text((x+4,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
sheet.save('ACTUAL-S06-V5-OWNER-FINAL.jpg',quality=94)
manifest={'picture':str(final),'sha256':sha(final),'bytes':final.stat().st_size,'frames':n,'fps':24,'duration_seconds':58.75,'time_base':'1/12288','preserved_V4_native_packets_and_frames':[[0,1296]],'native_rerendered':[[1296,1410]],'raw_exact_V4_bridge':[1296,1325],'Astra_exact_trajectory_receipts':len(orig),'Astra_decoded_tail_ssim_mean':sum(ssim)/len(ssim),'Astra_decoded_tail_ssim_min':min(ssim),'Astra_decoded_tail_ssim_frames':85,'all_native_packet_and_frame_hashes_match_segments':True,'correct_pts':True,'full_decode':True,'seek_samples':len(samples),'original_audio':'V4 AAC stream copy standalone','voice_shift_frames':186,'D084':[1180,1245],'D085':[1254,1324],'notes':'Owner-authorized exact Astra profile gait integration; existing four Foley steps aligned. No new voice, music, money or scenes.'}
Path('S06-V5-MANIFEST.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))
