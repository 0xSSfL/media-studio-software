from pathlib import Path
from PIL import Image,ImageDraw
import json,hashlib,subprocess,math
n=1410;old=Path('baseline/Houma-S06-End-of-Work-V3-Picture.mp4');final=Path('Houma-S06-End-of-Work-V4-Picture.mp4')
def run(args):subprocess.run(args,check=True)
def probe(p,*a):return json.loads(subprocess.check_output(['ffprobe','-v','error',*a,'-of','json',str(p)]))
def pk(p):return [q['data_hash'] for q in probe(p,'-select_streams','v:0','-show_packets','-show_data_hash','sha256','-show_entries','packet=data_hash')['packets']]
def md(p):
 raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-threads','1','-i',str(p),'-map','0:v:0','-f','framemd5','-'])
 return [l.split(b',')[-1].strip().decode() for l in raw.splitlines() if not l.startswith(b'#')]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def segment(a,b):
 p=Path(f'output-render/retained-{a:04}-{b:04}.mp4')
 run(['ffmpeg','-v','error','-xerror','-y','-ss',str(a/24),'-i',str(old),'-frames:v',str(b-a),'-an','-c:v','copy','-video_track_timescale','12288',str(p)]);return p
parts=[segment(0,1028),Path('output-render/hd-1028-1116.mp4'),segment(1116,1296),Path('output-render/hd-1296-1410.mp4')]
Path('concat-final.txt').write_text(''.join(f"file '{p}'\n" for p in parts))
run(['ffmpeg','-v','error','-xerror','-y','-f','concat','-auto_convert','0','-safe','0','-i','concat-final.txt','-c','copy','-video_track_timescale','12288','-movflags','+faststart',str(final)])
v=probe(final,'-count_frames','-show_streams')['streams'][0]
assert int(v['nb_read_frames'])==n and v['avg_frame_rate']=='24/1' and v['time_base']=='1/12288' and int(v['duration_ts'])==n*512 and (v['width'],v['height'])==(1280,720)
pt=probe(final,'-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration')['packets']
assert len(pt)==n and all(int(q['pts'])==i*512 and int(q['duration'])==512 for i,q in enumerate(pt))
run(['ffmpeg','-v','error','-xerror','-threads','1','-i',str(final),'-f','null','-'])
pp=pk(final);ff=md(final);op=pk(old);of=md(old)
assert pp==sum((pk(z) for z in parts),[]) and ff==sum((md(z) for z in parts),[])
assert pp[:1028]==op[:1028] and ff[:1028]==of[:1028] and pp[1116:1296]==op[1116:1296] and ff[1116:1296]==of[1116:1296]
rows={}
for z in ['hd-1028-1116','hd-1296-1410']:
 for q in json.load(open(f'output-render/{z}.json'))['records']:rows[q['f']]=q
contact=[]
for e in json.load(open('V4-CONTACT-EVENTS.json'))['contacts']:
 if e['kind']!='step' or e['frame'] not in rows:continue
 r=rows[e['frame']];q=next((z for z in r.get('gait',[]) if z['actor']==e['actor']),None)
 if q:
  k=e['foot'];pa=q['targets'][k][0]/640-1
  contact.append({'frame':e['frame'],'actor':e['actor'],'source_pan':e['pan'],'actual_target_pan':round(pa,3),'actual_error_px':math.dist(q['actual'][k],q['targets'][k]),'actual_support':q['support'],'foot':k,'terminal':e['detail'].startswith('final')})
assert all(abs(q['source_pan']-q['actual_target_pan'])<.003 for q in contact)
assert all(q['actual_support']==q['foot'] for q in contact if not q['terminal'])
Path('V4-ACTUAL-CONTACT-VERIFICATION.json').write_text(json.dumps(contact,indent=2))
samples=sorted(set(range(0,n,24))|set(range(1028,1116,3))|set(range(1324,1410,3))|{1027,1028,1071,1115,1116,1295,1296,1323,1324,1409})
for f in samples:
 run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(final),'-frames:v','1','-threads','1','-y',f'actual/{f:04}.png'])
for i in range(0,len(samples),12):
 sheet=Image.new('RGB',(1278,1040),'#101010');d=ImageDraw.Draw(sheet)
 for j,f in enumerate(samples[i:i+12]):
  x=j%3*426;y=j//3*260;im=Image.open(f'actual/{f:04}.png');sheet.paste(im.resize((426,240),Image.Resampling.LANCZOS),(x,y));d.text((x+4,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
 sheet.save(f'ACTUAL-S06-V4-{i//12+1:02}.jpg',quality=93)
fs=[1027,1028,1044,1059,1071,1084,1094,1104,1115,1116,1136,1176,1324,1336,1355,1369,1384,1402,1409]
# All exact native samples retained for contact chronology.
for f in fs:
 p=Path(f'actual/{f:04}.png')
 if not p.exists():run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(final),'-frames:v','1','-threads','1','-y',str(p)])
sheet=Image.new('RGB',(1278,7*260),'#101010');d=ImageDraw.Draw(sheet)
for j,f in enumerate(fs):
 x=j%3*426;y=j//3*260;im=Image.open(f'actual/{f:04}.png');sheet.paste(im.resize((426,240),Image.Resampling.LANCZOS),(x,y));d.text((x+4,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
sheet.save('ACTUAL-S06-V4-OWNER-FINAL.jpg',quality=94)
manifest={'picture':str(final),'sha256':sha(final),'bytes':final.stat().st_size,'frames':n,'fps':24,'duration_seconds':58.75,'time_base':'1/12288','preserved_V3_native_packets_and_frames':[[0,1028],[1116,1296]],'native_rerendered':[[1028,1116],[1296,1410]],'all_native_packet_and_frame_hashes_match_segments':True,'correct_pts':True,'full_decode':True,'seek_samples':len(samples),'actual_contact_verification':contact,'contact_map_sha256':sha(Path('V4-CONTACT-EVENTS.json')),'voice_shift_frames':186,'D084':[1180,1245],'D085':[1254,1324],'notes':'Owner directed path revision only. Rear-view silhouette uses exact approved cap, head outline, body, original bag and shoes; traverses center aperture via left aisle, outside follows clear diagonal right/front pavement. Original V3 cabinet, bag, phones, door/other story beats preserved. No paid services/new voice/music; independent final visual review pending.'}
Path('S06-V4-MANIFEST.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))
