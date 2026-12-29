from pathlib import Path
import subprocess,json,hashlib,math
from PIL import Image,ImageDraw
p=Path('Houma-S03-Bus-V4-Picture-0000-0656.mp4');old=Path('../s03-bus-v3/Houma-S03-Bus-V3-Picture-0000-0656.mp4')
def probe(path,*args):return json.loads(subprocess.check_output(['ffprobe','-v','error',*args,'-of','json',str(path)]))
v=probe(p,'-count_frames','-show_streams')['streams'][0]
assert int(v['nb_read_frames'])==656 and v['avg_frame_rate']=='24/1' and v['time_base']=='1/12288' and int(v['duration_ts'])==656*512 and [v['width'],v['height']]==[1280,720]
def packets(x):
 return probe(x,'-select_streams','v:0','-show_packets','-show_data_hash','sha256','-show_entries','packet=pts,duration,data_hash')['packets']
o=packets(old);n=packets(p);assert len(n)==656 and all(int(x['pts'])==512*i and int(x['duration'])==512 for i,x in enumerate(n))
assert all(o[i]['data_hash']==n[i]['data_hash'] for i in list(range(102))+list(range(572,612)))
subprocess.run(['ffmpeg','-v','error','-i',str(p),'-f','null','-'],check=True)
rows=[]
for q in sorted(Path('output-render').glob('hd-*.json')):rows+=json.load(open(q))['records']
assert [r['f'] for r in rows]==list(range(102,656))
phone=max(r.get('phone_grip_error',0) for r in rows)
assert phone<.01
seat=[r for r in rows if 'amin_hips' in r]
assert all(515<min(y for x,y in r['amin_hips'].values())<535 and 515<min(y for x,y in r['passenger_hips'].values())<535 for r in seat)
assert all(min(y for x,y in r['amin_ankles'].values())>580 and min(y for x,y in r['passenger_ankles'].values())>550 for r in seat)
turn={r['f']:r for r in seat};assert all(turn[f]['head_turn']==0 for f in range(102,174));assert all(turn[f]['head_turn']<=turn[f+1]['head_turn'] for f in range(173,197));assert all(turn[f]['head_turn']==1 for f in list(range(197,572))+list(range(612,656)));assert turn[170]['eye_lead']>0 and turn[170]['head_turn']==0
samples=[0,48,101,102,120,146,155,166,170,173,175,179,182,185,188,191,194,197,205,230,285,294,320,360,408,418,450,486,500,540,570,572,584,611,612,640,655]
actual=Path('actual-v4');actual.mkdir(exist_ok=True)
for f in samples:
 fn=actual/f'{f:04}.png';subprocess.run(['ffmpeg','-v','error','-ss',str(f/24),'-i',str(p),'-frames:v','1','-y',str(fn)],check=True);assert Image.open(fn).size==(1280,720)
for z in range(0,len(samples),12):
 sub=samples[z:z+12];sheet=Image.new('RGB',(3*426,4*260),'#101010');d=ImageDraw.Draw(sheet)
 for i,f in enumerate(sub):
  im=Image.open(actual/f'{f:04}.png').resize((426,240),Image.Resampling.LANCZOS);x=(i%3)*426;y=(i//3)*260;sheet.paste(im,(x,y));d.text((x+5,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
 sheet.save(f'ACTUAL-S03-V4-{z//12+1}.jpg',quality=94)
q={'picture_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'range':[0,656],'native':[1280,720],'stage':[2560,1440],'fps':24,'duration':656/24,'full_decode':'PASS','packet_pts_exact':True,'exact_retained_original_ranges':[[0,102],[572,612]],'sample_frames':samples,'max_phone_grip_px':phone,'seated_frames':len(seat),'initial_forward_hold':[102,174],'eyes_lead':[166,175],'continuous_head_turn':[173,197],'held_window_direction':[197,656],'interior':'plain teal upholstery and neutral wall trim; original rails and exterior preserved; V3 POV preserved bit-exact','parcel':'removed entirely, no prop or assistance','audio':'unchanged external','arrival':'owned by other source; untouched'}
Path('S03-V4-MANIFEST.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
