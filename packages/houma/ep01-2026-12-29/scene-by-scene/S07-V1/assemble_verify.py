from pathlib import Path
from PIL import Image,ImageDraw
import json,hashlib,subprocess,math
n=1320;final=Path('Houma-S07-The-Invitation-V1-Picture.mp4');old=Path('baseline/picture-only.mp4')
def run(args):subprocess.run(args,check=True)
def probe(p,*a):return json.loads(subprocess.check_output(['ffprobe','-v','error',*a,'-of','json',str(p)]))
def pk(p):return [q['data_hash'] for q in probe(p,'-select_streams','v:0','-show_packets','-show_data_hash','sha256','-show_entries','packet=data_hash')['packets']]
def md(p):
 raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-threads','1','-i',str(p),'-map','0:v:0','-f','framemd5','-'])
 return [l.split(b',')[-1].strip().decode() for l in raw.splitlines() if not l.startswith(b'#')]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
parts=[Path(f'output-render/hd-{a:04}-{b:04}.mp4') for a,b in [(0,440),(440,880),(880,1320)]]
Path('concat-final.txt').write_text(''.join(f"file '{p}'\n" for p in parts))
run(['ffmpeg','-v','error','-xerror','-y','-f','concat','-auto_convert','0','-safe','0','-i','concat-final.txt','-c','copy','-video_track_timescale','12288','-movflags','+faststart',str(final)])
v=probe(final,'-count_frames','-show_streams')['streams'][0]
assert int(v['nb_read_frames'])==n and v['avg_frame_rate']=='24/1' and v['time_base']=='1/12288' and int(v['duration_ts'])==n*512 and (v['width'],v['height'])==(1280,720)
pt=probe(final,'-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration')['packets']
assert len(pt)==n and all(int(q['pts'])==i*512 and int(q['duration'])==512 for i,q in enumerate(pt))
run(['ffmpeg','-v','error','-xerror','-threads','1','-i',str(final),'-f','null','-'])
pp=pk(final);ff=md(final);assert pp==sum((pk(z) for z in parts),[]) and ff==sum((md(z) for z in parts),[])
rows=[];raw={}
for p in parts:
 r=json.load(open(p.with_suffix('.json')));rows+=r['records'];raw.update(r['raw_sha256'])
assert [q['f'] for q in rows]==list(range(n))
h=[r['handle_grip_error'] for r in rows if 'handle_grip_error' in r];rk=[r['amin']['rack_grip_error'] for r in rows if r['amin'].get('rack_grip_error') is not None];pd=[r['pedal_contact'] for r in rows if r.get('pedal_contact') is not None]
g=[r['amin'].get('foot_error') for r in rows if r['amin'].get('foot_error') is not None]
assert max(h)<1e-6 and max(rk)<1e-6 and max(pd)<4.0
assert all(r['bike']['rear'][1]==568 and r['bike']['front'][1]==568 for r in rows if 'bike' in r)
assert all(r['bag']=='shoulder' for r in rows)
samples=sorted(set(range(0,n,24))|set(range(0,48,3))|set(range(511,599,3))|set(range(834,884,4))|set(range(960,1053,3))|set(range(1200,1320,6))|{47,48,511,551,552,598,599,872,997,1012,1048,1224,1225,1319})
for f in samples:
 run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(final),'-frames:v','1','-threads','1','-y',f'actual/{f:04}.png'])
for i in range(0,len(samples),12):
 sheet=Image.new('RGB',(1278,1040),'#101010');d=ImageDraw.Draw(sheet)
 for j,f in enumerate(samples[i:i+12]):
  x=j%3*426;y=j//3*260;im=Image.open(f'actual/{f:04}.png');sheet.paste(im.resize((426,240),Image.Resampling.LANCZOS),(x,y));d.text((x+4,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
 sheet.save(f'ACTUAL-S07-V1-{i//12+1:02}.jpg',quality=93)
fs=[0,24,47,48,220,430,511,551,552,576,598,599,706,810,850,872,971,997,1012,1048,1080,1180,1225,1319]
sheet=Image.new('RGB',(1278,8*260),'#101010');d=ImageDraw.Draw(sheet)
for j,f in enumerate(fs):
 p=Path(f'actual/{f:04}.png')
 if not p.exists():run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(final),'-frames:v','1','-threads','1','-y',str(p)])
 x=j%3*426;y=j//3*260;sheet.paste(Image.open(p).resize((426,240),Image.Resampling.LANCZOS),(x,y));d.text((x+4,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
sheet.save('ACTUAL-S07-V1-OWNER-FINAL.jpg',quality=94)
frames=[0,24,47,48,220,511,551,552,576,598,599,834,850,872,971,997,1012,1048,1225,1319]
Path('REPLAY-EXPECTED.json').write_text(json.dumps({str(f):raw[str(f)] for f in frames},indent=2))
manifest={'picture':str(final),'sha256':sha(final),'bytes':final.stat().st_size,'frames':n,'fps':24,'duration_seconds':55,'time_base':'1/12288','native_rerendered':[[0,1320]],'all_native_packet_and_frame_hashes_match_segments':True,'correct_pts':True,'full_decode':True,'seek_samples':len(samples),'handle_grip_max_error_px':max(h),'rack_grip_max_error_px':max(rk),'pedal_target_max_error_px':max(pd),'profile_ankle_max_error_px':max(g),'bag_shoes_continuous':True,'bike_road_contacts_ground_y':568,'curb_road_boundary_y':515,'original_dialogue':'D086–D096 exact unchanged lengths/times. Root targeted Taher volume only; audio mux separately.','notes':'Recovered original evening scene source and art; no new voice/music/spend; independent actual review required.'}
Path('S07-V1-MANIFEST.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))
