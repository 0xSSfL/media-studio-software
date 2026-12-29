import json,subprocess,hashlib,pathlib,math
from PIL import Image,ImageDraw
from pathlib import Path
p=Path('Houma-S03-Bus-Picture-0000-0656.mp4')
def run(a):return subprocess.check_output(a)
probe=json.loads(run(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(p)]))
v=probe['streams'][0];assert len(probe['streams'])==1 and v['width']==1280 and v['height']==720 and v['avg_frame_rate']=='24/1' and int(v['nb_read_frames'])==656
assert v['time_base']=='1/12288' and int(v['duration_ts'])==656*512
pack=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration','-of','json',str(p)]))['packets']
assert len(pack)==656 and all(int(row['pts'])==i*512 and int(row['duration'])==512 for i,row in enumerate(pack))
subprocess.run(['ffmpeg','-v','error','-i',str(p),'-f','null','-'],check=True)
rows=[]
mid='hd-0438-0534.json' if (Path('output-render')/'hd-0438-0534.json').exists() else 'hd-0438-0656.json'
for q in ('hd-0000-0220.json','hd-0220-0438.json',mid,'hd-0534-0656.json'):
 block=json.load(open(Path('output-render')/q))['records'];rows.extend(r for r in block if q!='hd-0438-0656.json' or r['f']<534)
assert [r['f'] for r in rows]==list(range(656))
grips=[r.get('rail_error',0) for r in rows];parcel=[r.get('parcel_grip_error',r.get('other',0)) for r in rows];both=[r.get('residual',0) for r in rows]
assert max(grips)<.01 and max(parcel)<.01 and max(both)<.01,(max(grips),max(parcel),max(both))
walk=[g for r in rows for g in r['gait'] if g.get('active')]
samples=[0,24,48,72,96,101,102,120,146,155,170,205,230,285,294,320,360,408,418,450,486,487,500,510,525,540,550,570,571,584,600,611,612,624,640,655]
out=Path('actual');out.mkdir(exist_ok=True)
for f in samples:
 fn=out/f'{f:04}.png'
 subprocess.run(['ffmpeg','-v','error','-ss',str(f/24),'-i',str(p),'-frames:v','1','-y',str(fn)],check=True)
 assert Image.open(fn).size==(1280,720)
for z in range(0,len(samples),12):
 sub=samples[z:z+12]; sheet=Image.new('RGB',(3*426,4*260),'#101010');d=ImageDraw.Draw(sheet)
 for i,f in enumerate(sub):
  im=Image.open(out/f'{f:04}.png').resize((426,240),Image.Resampling.LANCZOS);x=(i%3)*426;y=(i//3)*260;sheet.paste(im,(x,y));d.text((x+5,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
 sheet.save(f'ACTUAL-S03-BUS-{z//12+1}.jpg',quality=94)
q={'picture_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'range':[0,656],'full_scene_frames':728,'duration':656/24,'fps':24,'native':[1280,720],'stage':[2560,1440],'full_decode':'PASS','packet_pts_exact':True,'sampled_native_frames':samples,'rail_grip_max_px':max(grips),'parcel_grip_max_px':max(parcel),'assist_grip_max_px':max(both),'gait_active_frames':len(walk),'gait_error_max_px':max(g['target_error'] for g in walk),'gait_crossed':sum(g['screen_crossed'] for g in walk),'voice_mix':'separate unchanged; no voice in picture'}
Path('S03-BUS-MANIFEST.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
