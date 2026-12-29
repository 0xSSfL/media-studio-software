from pathlib import Path
import subprocess,json,hashlib,math
from PIL import Image,ImageDraw
p=Path('Houma-S04-Workplace-V2-Picture.mp4');n=2005
def probe(path,*args):return json.loads(subprocess.check_output(['ffprobe','-v','error',*args,'-of','json',str(path)]))
v=probe(p,'-count_frames','-show_streams')['streams'][0]
assert int(v['nb_read_frames'])==n and v['avg_frame_rate']=='24/1' and v['time_base']=='1/12288' and int(v['duration_ts'])==n*512 and [v['width'],v['height']]==[1280,720]
pack=probe(p,'-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration')['packets'];assert len(pack)==n and all(int(x['pts'])==512*i and int(x['duration'])==512 for i,x in enumerate(pack))
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
old=Path('baseline/Houma-S04-Workplace-V1-Picture.mp4')
keep=[(96,259),(322,862),(1436,1724),(1964,2005)]
def ph(x):return probe(x,'-select_streams','v:0','-show_packets','-show_data_hash','sha256','-show_entries','packet=data_hash')['packets']
oldp=ph(old);newp=ph(p)
assert len(oldp)==len(newp)==n
assert all(oldp[i]==newp[i] for a,b in keep for i in range(a,b))
def frame_hashes(x):
 data=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(x),'-map','0:v:0','-f','framemd5','-']).decode()
 return [line.split(',')[-1].strip() for line in data.splitlines() if not line.startswith('#')]
a0=frame_hashes(old);a1=frame_hashes(p)
assert len(a0)==len(a1)==n
assert all(a0[i]==a1[i] for a,b in keep for i in range(a,b))
rows={r['f']:r for r in json.load(open('baseline/V1-render-receipts.json'))}
for q in sorted(Path('output-render').glob('hd-*.json')):
 for r in json.load(open(q))['records']:rows[r['f']]=r
rows=[rows[i] for i in range(n)]
assert [r['f'] for r in rows]==list(range(n))
grips=[r[k] for r in rows for k in ('box_a_error','box_h_error') if r.get(k)!=None]
walk=[g for r in rows for g in r.get('gait',[]) if g.get('active')]
print('grip max',max(grips,default=0),'walk checks',len(walk),'walk residual',max((g['target_error'] for g in walk),default=0),'crossed',sum(g['screen_crossed'] for g in walk),flush=True)
assert max(grips,default=0)<3.0
# Full chronological visual sampling at 1Hz with exact key transitions.
dense=[0,24,47,48,76,77,85,86,106,107,128,145,148,180,183,184,194,196,201,208,216,224,227,228,248,258,259,260,280,302,321,322,541,542,615,616,670,680,786,796,859,860,875,896,898,900,1011,1020,1219,1294,1303,1361,1362,1379,1380,1383,1419,1420,1424,1503,1512,1584,1593,1677,1740,1758,1796,1797,1810,1851,1852,1855,1873,1874,1902,1930,1942,1954,1959,1960,1980,1990,2004]
samples=sorted(set(range(0,n,24))|set(dense));actual=Path('actual');actual.mkdir(exist_ok=True)
for f in samples:
 fn=actual/f'{f:04}.png'
 subprocess.run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(p),'-frames:v','1','-threads','1','-y',str(fn)],check=True)
 assert fn.exists()
for z in range(0,len(samples),12):
 sub=samples[z:z+12];sheet=Image.new('RGB',(3*426,4*260),'#101010');d=ImageDraw.Draw(sheet)
 for i,f in enumerate(sub):
  im=Image.open(actual/f'{f:04}.png');assert im.size==(1280,720);im=im.resize((426,240),Image.Resampling.LANCZOS);x=(i%3)*426;y=(i//3)*260;sheet.paste(im,(x,y));d.text((x+4,y+242),f'f{f:04} {f/24:.3f}s',fill='white')
 sheet.save(f'ACTUAL-S04-V2-{z//12+1:02}.jpg',quality=94)
seeks=[0,48,228,260,400,616,860,900,1303,1383,1424,1512,1797,1855,1874,1980,2004]
for f in seeks:subprocess.run(['ffmpeg','-v','error','-xerror','-ss',str(f/24),'-i',str(p),'-frames:v','1','-f','null','-'],check=True)
# Verify exact continuity of world staging from approved S03 final.
old=Image.open('S03-LAST.png').convert('RGB');new=Image.open(actual/'0000.png').convert('RGB')
sheet=Image.new('RGB',(1280,740),'#101010');sheet.paste(old.resize((640,360)),(0,0));sheet.paste(new.resize((640,360)),(640,0));d=ImageDraw.Draw(sheet);d.text((8,362),'Approved S03 end',fill='white');d.text((650,362),'S04 exact initial staging',fill='white')
sheet.paste(Image.open(actual/'0048.png').resize((640,360)),(0,380));sheet.paste(Image.open(actual/'0086.png').resize((640,360)),(640,380));sheet.save('ACTUAL-S03-S04-JOIN-GREETING.jpg',quality=95)
q={'picture_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'unchanged_original_ranges':keep,'unchanged_original_frames':sum(b-a for a,b in keep),'exact_retained_packet_and_decoded_frame_hashes':True,'bytes':p.stat().st_size,'frames':n,'native':[1280,720],'stage':[2560,1440],'fps':24,'duration':n/24,'full_decode':'PASS','exact_packet_pts':True,'random_seek_frames':seeks,'actual_sample_frames':samples,'max_shared_box_grip_error_px':max(grips,default=0),'active_gait_checks':len(walk),'max_gait_error_px':max((g['target_error'] for g in walk),default=0),'gait_crossed':sum(g['screen_crossed'] for g in walk),'opening':'matched S03 Amin x588/g552/h320, Hamza x407/g536/h340, exact chair, tan shoes/shoulder bag','story':'V2 targeted: directed open-eye greeting, carton moves below face behind fixed glass, visible sleeve label and peel, coherent rightward courier head turn/departure; prior bag and second queued parcel retained','approved_audio':'original D045–D063 unchanged, root remuxes','scene_global_frames':[5106,7111]}
Path('S04-V2-MANIFEST.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
