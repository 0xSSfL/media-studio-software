from pathlib import Path
import json,hashlib,subprocess
from PIL import Image,ImageDraw
import numpy as np
n=1188;p=Path('Houma-S06-End-of-Work-V2-Picture.mp4')
old=Path('baseline/Houma-S06-End-of-Work-V1-Picture.mp4')
retained=[(0,38),(327,341),(469,559),(859,1188)]
revised=[(38,327),(341,469),(559,859)]
segments=[]
for a,b in retained:
 target=Path(f'output-render/old-{a:04}-{b:04}.mp4')
 subprocess.run(['ffmpeg','-v','error','-xerror','-y','-ss',str(a/24),'-i',str(old),'-frames:v',str(b-a),'-an','-c:v','copy','-video_track_timescale','12288',str(target)],check=True)
 segments.append((a,b,target,False))
for a,b in revised:segments.append((a,b,Path(f'output-render/hd-{a:04}-{b:04}.mp4'),True))
segments.sort()
Path('concat-final.txt').write_text(''.join("file '"+str(i[2])+"'\n" for i in segments))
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
assert pp==sum((packets(s[2]) for s in segments),[])
assert ff==sum((frames(s[2]) for s in segments),[])
for a,b in retained:assert pp[a:b]==op[a:b] and ff[a:b]==of[a:b]
rows=json.load(open('baseline/V1-render-receipts.json'))
for a,b in revised:rows[a:b]=json.load(open(f'output-render/hd-{a:04}-{b:04}.json'))['records']
assert [r['f'] for r in rows]==list(range(n))
contact=[(r['f'],k,e) for r in rows for k,e in r.get('contacts',{}).items()]
contact += [(r['f'],k,r[k]) for r in rows for k in ('door_grip_error','bikegrip_error') if r.get(k) is not None]
contact.sort(key=lambda x:x[-1],reverse=True)
gaits=[(r['f'],g) for r in rows for g in r.get('gait',[]) if g.get('active')]
dense=[0,12,23,24,37,38,59,60,95,96,202,203,211,212,326,327,340,341,346,351,347,367,368,459,460,468,469,490,558,559,567,568,632,633,648,649,652,653,738,747,779,780,785,790,795,810,811,812,834,841,842,843,844,854,855,866,880,890,898,899,904,905,912,915,916,924,932,933,934,938,940,945,948,949,950,955,960,965,966,967,968,974,982,990,992,993,994,1059,1068,1137,1138,1147,1156,1170,1187]
samples=sorted(set(range(0,n,24))|set(dense))
for f in samples:
 subprocess.run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(p),'-frames:v','1','-threads','1','-y',f'actual/{f:04}.png'],check=True)
for z in range(0,len(samples),12):
 sub=samples[z:z+12];sheet=Image.new('RGB',(3*426,4*260),'#101010');d=ImageDraw.Draw(sheet)
 for i,f in enumerate(sub):
  im=Image.open(f'actual/{f:04}.png');assert im.size==(1280,720);x=(i%3)*426;y=(i//3)*260;sheet.paste(im.resize((426,240),Image.Resampling.LANCZOS),(x,y));d.text((x+4,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
 sheet.save(f'ACTUAL-S06-{z//12+1:02}.jpg',quality=94)
seeks=[0,23,38,60,326,327,368,469,568,633,780,812,842,899,932,960,968,992,1187]
for f in seeks:subprocess.run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(p),'-frames:v','1','-f','null','-'],check=True)
old=Image.open('S05-LAST.png').convert('RGB');new=Image.open('actual/0000.png').convert('RGB')
sheet=Image.new('RGB',(1280,740),'#101010');d=ImageDraw.Draw(sheet)
for i,(im,lab) in enumerate([(old,'S05 approved last frame'),(new,'S06 exact matched initial seating'),(Image.open('actual/0023.png'),'Lunch end, rising'),(Image.open('actual/0059.png'),'Motivated afternoon time cut; bag and phone retained')]):
 x=(i%2)*640;y=(i//2)*370;sheet.paste(im.resize((640,360)),(x,y));d.text((x+5,y+359),lab,fill='white')
sheet.save('ACTUAL-S05-S06-TIME-CUT.jpg',quality=95)
q={'picture_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'frames':n,'native':[1280,720],'stage':[2560,1440],'fps':24,'duration':n/24,'full_decode':'PASS','exact_packet_pts':True,'exact_packet_and_decoded_frame_sources':True,'random_seek_frames':seeks,'actual_sample_frames':samples,'worst_grip_receipts':contact[:20],'gait_active':len(gaits),'gait_max_residual':max((g.get('target_error',0) for f,g in gaits),default=0),'gait_crossed':sum(g.get('screen_crossed',False) for f,g in gaits),'story':'exact matched lunch end then afternoon cut, phone visible before ring/grasp/lower into pocket, exact S02 roadside bike, single label, physical shared lift and supported setdown, original bag retrieval, Hamza physically closes actual exterior door then farewell','approved_audio':'original D075–D085 unchanged; root remuxes','scene_global_frames':[8348,9536],'revised_ranges':revised,'retained_ranges':retained,'retained_frame_count':sum(b-a for a,b in retained),'all_retained_V1_packet_and_frame_hashes_exact':True,'decoded_opening_rgb_mae_vs_S05':float(np.mean(abs(np.array(old,float)-np.array(new,float))))}
Path('S06-V2-MANIFEST.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
