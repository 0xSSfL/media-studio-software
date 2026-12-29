from pathlib import Path
import json,hashlib,subprocess,math
from PIL import Image,ImageDraw
n=1237;p=Path('Houma-S05-Lunch-V1-Picture.mp4')
parts=sorted(Path('output-render').glob('hd-*.mp4'))
assert len(parts)==3
# Use exact new first 176 frames and copy all later original packet payloads.
subprocess.run(['ffmpeg','-v','error','-y','-ss','7.333333333','-i',str(parts[0]),'-c:v','copy','-an','-video_track_timescale','12288','output-render/retained-0176-0410.mp4'],check=True)
Path('concat-final.txt').write_text("file 'patch-render/hd-0000-0144.mp4'\nfile 'patch-render/hd-0144-0176.mp4'\nfile 'output-render/retained-0176-0410.mp4'\n"+''.join("file '"+str(i)+"'\n" for i in parts[1:]))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-auto_convert','0','-safe','0','-i','concat-final.txt','-c','copy','-video_track_timescale','12288','-movflags','+faststart',str(p)],check=True)
def probe(path,*a):return json.loads(subprocess.check_output(['ffprobe','-v','error',*a,'-of','json',str(path)]))
v=probe(p,'-count_frames','-show_streams')['streams'][0]
assert int(v['nb_read_frames'])==n and v['avg_frame_rate']=='24/1' and v['time_base']=='1/12288' and int(v['duration_ts'])==n*512 and [v['width'],v['height']]==[1280,720]
pack=probe(p,'-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration')['packets']
assert len(pack)==n and all(int(x['pts'])==512*i and int(x['duration'])==512 for i,x in enumerate(pack))
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
# Exact final stream-copy correspondence for all retained and revised frames.
def packets(path):return [q['data_hash'] for q in probe(path,'-select_streams','v:0','-show_packets','-show_data_hash','sha256','-show_entries','packet=data_hash')['packets']]
def frames(path):
 raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(path),'-map','0:v:0','-f','framemd5','-'])
 return [ln.split(b',')[-1].strip() for ln in raw.splitlines() if not ln.startswith(b'#')]
newpatch=Path('patch-render/hd-0000-0144.mp4');tailpatch=Path('patch-render/hd-0144-0176.mp4')
assert packets(p)==packets(newpatch)+packets(tailpatch)+packets(parts[0])[176:]+packets(parts[1])+packets(parts[2])
assert frames(p)==frames(newpatch)+frames(tailpatch)+frames(parts[0])[176:]+frames(parts[1])+frames(parts[2])

rows=[]
for q in sorted(Path('output-render').glob('hd-*.json')):rows+=json.load(open(q))['records']
rows=json.load(open('patch-render/hd-0000-0144.json'))['records']+json.load(open('patch-render/hd-0144-0176.json'))['records']+rows[176:]
assert [r['f'] for r in rows]==list(range(n))
contact=[(r['f'],k,v) for r in rows for k,v in r['contact'].items()];contact.sort(key=lambda x:x[-1],reverse=True)
samples=sorted(set(range(0,n,24))|set([0,24,31,32,40,47,48,65,89,90,100,115,116,122,123,124,125,207,217,330,331,358,359,455,464,527,536,687,696,771,780,870,879,983,992,995,996,1012,1027,1028,1044,1059,1060,1076,1077,1085,1086,1100,1106,1107,1110,1120,1130,1131,1146,1159,1163,1164,1170,1181,1182,1200,1236]))
for f in samples:
 subprocess.run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(p),'-frames:v','1','-threads','1','-y',f'actual/{f:04}.png'],check=True)
for z in range(0,len(samples),12):
 sub=samples[z:z+12];sheet=Image.new('RGB',(3*426,4*260),'#101010');d=ImageDraw.Draw(sheet)
 for i,f in enumerate(sub):
  im=Image.open(f'actual/{f:04}.png');assert im.size==(1280,720);x=(i%3)*426;y=(i//3)*260;sheet.paste(im.resize((426,240),Image.Resampling.LANCZOS),(x,y));d.text((x+4,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
 sheet.save(f'ACTUAL-S05-{z//12+1:02}.jpg',quality=94)
seeks=[0,31,32,48,123,359,410,536,820,992,1028,1060,1086,1107,1131,1164,1182,1236]
for f in seeks:subprocess.run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(p),'-frames:v','1','-f','null','-'],check=True)
old=Image.open('S04-LAST.png').convert('RGB');sheet=Image.new('RGB',(1280,740),'#101010');d=ImageDraw.Draw(sheet)
for i,(im,lab) in enumerate([(old,'S04 approved final: bag and carton collection'),(Image.open('actual/0000.png'),'S05 deliberate lunch time cut'),(Image.open('actual/0040.png'),'Shared seated lunch, same bag on chair'),(Image.open('actual/0100.png'),'Bread transfer to Hamza')]):
 x=(i%2)*640;y=(i//2)*370;sheet.paste(im.resize((640,360)),(x,y));d.text((x+5,y+359),lab,fill='white')
sheet.save('ACTUAL-S04-S05-TIME-CUT.jpg',quality=95)
q={'picture_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'frames':n,'native':[1280,720],'stage':[2560,1440],'fps':24,'duration':n/24,'full_decode':'PASS','exact_packet_pts':True,'exact_packet_and_decoded_frame_sources':True,'random_seek_frames':seeks,'actual_sample_frames':samples,'worst_grip_receipts':contact[:15],'story':'motivated lunch time cut, same bag on chair, two seated characters and two physical breads, no repeated extra, bottle cap removal/return','approved_audio':'original D064–D074 unchanged; root remuxes','scene_global_frames':[7111,8348],'opening_patch':[0,176],'retained_original_render':[176,1237],'retained_frame_count':1061}
Path('S05-V1-MANIFEST.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
