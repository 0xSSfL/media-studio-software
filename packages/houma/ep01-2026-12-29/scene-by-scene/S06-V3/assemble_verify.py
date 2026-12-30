from pathlib import Path
import json,hashlib,subprocess
from PIL import Image,ImageDraw
import numpy as np,math
n=1410;p=Path('Houma-S06-End-of-Work-V3-Picture.mp4')
old=Path('baseline/Houma-S06-End-of-Work-V2-Picture.mp4')
prefix=Path('output-render/old-0000-0811.mp4')
subprocess.run(['ffmpeg','-v','error','-xerror','-y','-i',str(old),'-frames:v','811','-an','-c:v','copy','-video_track_timescale','12288',str(prefix)],check=True)
parts=[prefix,Path('output-render/hd-0811-1000.mp4'),Path('output-render/hd-1000-1200.mp4'),Path('output-render/hd-1200-1410.mp4')]
Path('concat-final.txt').write_text(''.join("file '"+str(s)+"'\n" for s in parts))
subprocess.run(['ffmpeg','-v','error','-xerror','-y','-f','concat','-auto_convert','0','-safe','0','-i','concat-final.txt','-c','copy','-video_track_timescale','12288','-movflags','+faststart',str(p)],check=True)
def probe(path,*a):return json.loads(subprocess.check_output(['ffprobe','-v','error',*a,'-of','json',str(path)]))
v=probe(p,'-count_frames','-show_streams')['streams'][0]
assert int(v['nb_read_frames'])==n and v['avg_frame_rate']=='24/1' and v['time_base']=='1/12288' and int(v['duration_ts'])==n*512 and [v['width'],v['height']]==[1280,720]
pack=probe(p,'-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration')['packets']
assert len(pack)==n and all(int(x['pts'])==512*i and int(x['duration'])==512 for i,x in enumerate(pack))
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
def packets(path):return [q['data_hash'] for q in probe(path,'-select_streams','v:0','-show_packets','-show_data_hash','sha256','-show_entries','packet=data_hash')['packets']]
def frames(path):
 raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(path),'-map','0:v:0','-f','framemd5','-'])
 return [ln.split(b',')[-1].strip() for ln in raw.splitlines() if not ln.startswith(b'#')]
pp=packets(p);ff=frames(p);op=packets(old);of=frames(old)
assert pp==sum((packets(s) for s in parts),[])
assert ff==sum((frames(s) for s in parts),[])
assert pp[:811]==op[:811] and ff[:811]==of[:811]
rows=json.load(open('baseline/V2-render-receipts.json'))[:811]
for q in ('hd-0811-1000.json','hd-1000-1200.json','hd-1200-1410.json'):rows+=json.load(open(Path('output-render')/q))['records']
assert [r['f'] for r in rows]==list(range(n))
contact=[(r['f'],k,e) for r in rows for k,e in r.get('contacts',{}).items()]
contact += [(r['f'],k,r[k]) for r in rows for k in ('door_grip_error','bikegrip_error') if r.get(k) is not None]
contact.sort(key=lambda x:x[-1],reverse=True)
gaits=[(r['f'],g) for r in rows for g in r.get('gait',[]) if g.get('active')]
plan=json.load(open('V3-CONTACT-EVENTS.json'));ev=plan['contacts'];checks=[]
for e in ev:
 if e['kind']!='step':continue
 r=rows[e['frame']];g=next((g for g in r.get('gait',[]) if g['actor']==e['actor']),None)
 if g:
  k=e['foot'];target=g['targets'][k];act=g['actual'][k]
  checks.append({'frame':e['frame'],'actor':e['actor'],'foot':k,'source_pan':e['pan'],'actual_target_pan':round(target[0]/640-1,3),'actual_error_px':math.dist(target,act),'support_matches':g['support']==k,'terminal_step':e.get('detail','').startswith('final')})
 else:checks.append({'frame':e['frame'],'actor':e['actor'],'note':'stationary anchor at landing / editorial cut; see actual decoded image'})
assert all(abs(c['actual_target_pan']-c['source_pan'])<=.003 for c in checks if 'actual_target_pan' in c)
Path('V3-ACTUAL-CONTACT-VERIFICATION.json').write_text(json.dumps({'checks':checks,'contact_events':ev,'source':'native render gait receipt'},indent=2))
dense=[811,843,844,850,861,878,890,905,920,932,942,944,956,963,964,976,989,999,1000,1014,1027,1028,1044,1054,1063,1073,1082,1091,1101,1115,1116,1127,1136,1148,1157,1165,1176,1179,1180,1244,1245,1254,1323,1324,1336,1358,1369,1381,1402,1409]
samples=sorted(set(range(0,n,24))|set(range(844,1180,6))|set(range(1324,n,6))|set(dense)|{r['frame'] for r in ev})
for f in samples:
 subprocess.run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(p),'-frames:v','1','-threads','1','-y',f'actual/{f:04}.png'],check=True)
for z in range(0,len(samples),12):
 sub=samples[z:z+12];sheet=Image.new('RGB',(3*426,4*260),'#101010');d=ImageDraw.Draw(sheet)
 for i,f in enumerate(sub):
  im=Image.open(f'actual/{f:04}.png');assert im.size==(1280,720);x=(i%3)*426;y=(i//3)*260;sheet.paste(im.resize((426,240),Image.Resampling.LANCZOS),(x,y));d.text((x+4,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
 sheet.save(f'ACTUAL-S06-V3-{z//12+1:02}.jpg',quality=94)
# Exact final decoded sequence replacing superseded preflight board.
board=[(890,'shared carry toward rear cabinet'),(942,'supported placement on cabinet'),(944,'release; one stored carton'),(963,'Amin turns to bag; Hamza waits'),(964,'motivated closer aisle shot'),(1000,'grasp; both shoes grounded'),(1014,'bag lifted with planted stance'),(1028,'bag worn; begins exit'),(1101,'Amin approaching actual doorway first'),(1115,'Amin beyond threshold; Hamza inside'),(1116,'Amin outside, Hamza follows'),(1127,'Hamza exits after Amin'),(1157,'physically closes actual door'),(1176,'door closed; natural pause'),(1180,'farewell line starts'),(1324,'reply ends, reaction'),(1369,'calm planted departure'),(1409,'settled cut')]
sheet=Image.new('RGB',(3*426,6*260),'#101010');d=ImageDraw.Draw(sheet)
for i,(f,l) in enumerate(board):
 if not Path(f'actual/{f:04}.png').exists():subprocess.run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(p),'-frames:v','1','-threads','1','-y',f'actual/{f:04}.png'],check=True)
 x=i%3*426;y=i//3*260;sheet.paste(Image.open(f'actual/{f:04}.png').resize((426,240),Image.Resampling.LANCZOS),(x,y));d.text((x+4,y+242),f'f{f:04} {l}',fill='white')
sheet.save('ACTUAL-S06-V3-OWNER-FINAL.jpg',quality=95)
seeks=[0,38,327,469,779,811,861,920,942,964,1000,1028,1063,1115,1116,1136,1176,1180,1254,1324,1336,1370,1409]
for f in seeks:subprocess.run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(p),'-frames:v','1','-f','null','-'],check=True)
q={'picture_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'frames':n,'native':[1280,720],'stage':[2560,1440],'fps':24,'duration':n/24,'full_decode':'PASS','exact_packet_pts':True,'exact_packet_and_decoded_frame_sources':True,'random_seek_frames':seeks,'actual_sample_frames':samples,'worst_grip_receipts':contact[:20],'gait_active':len(gaits),'gait_max_residual':max((g.get('target_error',0) for f,g in gaits),default=0),'gait_crossed':sum(g.get('screen_crossed',False) for f,g in gaits),'story':'joint carry to rear cabinet raised storage, physical placement and separate departure, Amin retrieves bag and physically crosses threshold first, Hamza follows and closes door, calmer farewell walk with separate anticipation/settle','approved_audio':'D075–D083 unchanged; D084/D085 identical samples shifted 186 frames / 7.75s; root remuxes approved ambience/Foley','scene_global_frames':[8348,9758],'retained_V2_range':[0,811],'retained_V2_frames':811,'voice_shift_frames':186,'final_extension_frames':222,'contacts':'V3-CONTACT-EVENTS.json and V3-ACTUAL-CONTACT-VERIFICATION.json'}
Path('S06-V3-MANIFEST.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
