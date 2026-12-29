"""Frame-exact, non-destructive picture conform, original mixed AAC untouched.

Incoming patches may use B frames. Normalize only those clips plus the few
unmodified boundary frames before the next original closed-GOP keyframe.
Original encoded picture packets outside affected spans stay byte-identical.
"""
from pathlib import Path
import json, hashlib, subprocess as sp, bisect, sys
ROOT=Path(__file__).resolve().parent
BASE=(ROOT/'../../phone-day-fix/Houma-EP01-Monday-Master.mp4').resolve()
OUT=ROOT/'Houma-EP01-Continuity-QA-Master-v2.mp4'
F=19256; TB=12288; STEP=512
def run(*args):return sp.check_output(args,stderr=sp.STDOUT)
def ff(*args):sp.run(['ffmpeg','-nostdin','-v','error','-y',*map(str,args)],check=True)
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as i:
  for b in iter(lambda:i.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def packets(p,strict=True):
 d=json.loads(run('ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,dts,duration,data_hash,flags','-show_data_hash','sha256','-of','json',str(p)))['packets']
 if strict:assert all(int(x['pts'])==i*STEP and int(x['dts'])==i*STEP and int(x['duration'])==STEP for i,x in enumerate(d)),str(p)
 return d
def hashes(s):return [x['data_hash'] for x in s]
def stream(p):
 return json.loads(run('ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,has_b_frames,time_base,r_frame_rate,profile,level,pix_fmt,color_range','-of','json',str(p)))['streams'][0]
def audio(p,codec):
 return run('ffmpeg','-v','error','-i',str(p),'-map','0:a:0','-c:a',codec,'-f','hash','-hash','sha256','-').decode().strip()
def sec(fr):return f'{fr/24:.9f}'
def normalize(src,dst,n,seek=None):
 args=['-threads','2']
 if seek is not None:args+=['-ss',sec(seek)]
 ff(*args,'-i',src,'-map','0:v:0','-an','-frames:v',n,'-vf','setpts=N/(24*TB),fps=24,format=yuv420p,setsar=1','-r','24','-fps_mode','cfr','-c:v','libx264','-profile:v','baseline','-level:v','3.1','-preset','veryfast','-crf','15','-threads','2','-g','48','-bf','0','-video_track_timescale',TB,dst)
def copy(src,dst,n,seek=None):
 args=[]
 if seek is not None:args+=['-ss',sec(seek)]
 ff(*args,'-i',src,'-map','0:v:0','-an','-frames:v',n,'-c:v','copy','-video_track_timescale',TB,dst)
assert sha(BASE)=='979edf00f88cf7439716439dbd3fc81d6ba18aff3931a4257123fc3ceecc9240'
base=packets(BASE);assert len(base)==F
keys=[i for i,x in enumerate(base) if 'K' in x.get('flags','')];assert keys[0]==0
spec=json.loads((ROOT/'patches.json').read_text());spec=sorted(spec,key=lambda x:x['start'])
assert all(0<=p['start']<p['end']<=F for p in spec)
assert all(a['end']<=b['start'] for a,b in zip(spec,spec[1:]))
parts=ROOT/'parts';parts.mkdir(exist_ok=True)
records=[];expected=[];unchanged=0;bridges=0;at=0
def add(a,b,path,mode,verify=None):
 global unchanged,bridges
 n=b-a;data=packets(path);assert len(data)==n,(path,n,len(data))
 h=hashes(data)
 if verify is not None:assert h==verify,(path,'packet mismatch')
 if mode=='original-copy':unchanged+=n
 if mode=='original-bridge':bridges+=n
 expected.extend(h)
 records.append({'start':a,'end':b,'file':str(path.relative_to(ROOT)),'mode':mode,'sha256':sha(path)})
def gap(a,b):
 if a>=b:return
 # SPS/range changes at 9306 produce a 36-frame visual colour shift on
 # sequential decode (seek-only inspection missed it). Normalize this
 # boundary GOP from the exact original, resume untouched at next IDR.
 idx=bisect.bisect_right(keys,a) if a==9306 else bisect.bisect_left(keys,a)
 k=keys[idx] if idx<len(keys) else F
 end=min(b,k)
 if end>a:
  p=parts/f'{a:05d}-{end:05d}-bridge.mp4';normalize(BASE,p,end-a,a);add(a,end,p,'original-bridge');a=end
 if a<b:
  assert a in keys
  p=parts/f'{a:05d}-{b:05d}-original.mp4';copy(BASE,p,b-a,a);add(a,b,p,'original-copy',hashes(base[a:b]))
def patch(r):
 a,b=r['start'],r['end'];src=(ROOT/r['file']).resolve();assert src.is_file()
 if 'sha256' in r:assert sha(src)==r['sha256'],src
 s=stream(src);assert s['width']==1280 and s['height']==720 and s['r_frame_rate']=='24/1',s
 raw=packets(src,False);assert len(raw)==b-a,(src,len(raw),b-a)
 p=parts/f'{a:05d}-{b:05d}-patch.mp4'
 # Existing verified no-B 24fps native encoded streams can pass unchanged.
 direct=s['has_b_frames']==0 and s['time_base']=='1/12288' and all(int(x['pts'])==i*STEP and int(x['dts'])==i*STEP and int(x['duration'])==STEP for i,x in enumerate(raw))
 if direct:
  copy(src,p,b-a);add(a,b,p,'patch-copy',hashes(raw))
 else:
  normalize(src,p,b-a);add(a,b,p,'patch-normalized')
 for rec in [records[-1]]:rec['source']=r['file'];rec['source_sha256']=sha(src)
for r in spec:
 gap(at,r['start']);patch(r);at=r['end']
gap(at,F)
assert len(expected)==F
concat=ROOT/'concat.txt';concat.write_text(''.join("file '"+rec['file']+"'\n" for rec in records))
ff('-f','concat','-safe','0','-i',concat,'-i',BASE,'-map','0:v:0','-map','1:a:0','-c','copy','-bsf:v','setts=pts=N*512:dts=N*512:duration=512','-video_track_timescale',TB,'-movflags','+faststart',OUT)
final_data=packets(OUT);final=hashes(final_data)
changed_packet_headers=[i for i,(a,b) in enumerate(zip(final,expected)) if a!=b]
assert len(final)==len(expected)==F and all('K' in final_data[i]['flags'] for i in changed_packet_headers)
# concat demuxer inserts AVC parameter sets on IDR packets. Prove decoded
# frame content, not merely header equality, across every input segment.
def framemd5(p):
 out=run('ffmpeg','-nostdin','-v','error','-threads','2','-i',str(p),'-map','0:v:0','-an','-pix_fmt','yuv420p','-fps_mode','passthrough','-f','framemd5','-').decode()
 return [x.rsplit(',',1)[1].strip() for x in out.splitlines() if x and not x.startswith('#')]
all_decoded=[]
for rec in records:
 h=framemd5(ROOT/rec['file']);assert len(h)==rec['end']-rec['start'];all_decoded.extend(h)
final_decoded=framemd5(OUT)
assert final_decoded==all_decoded,(len(final_decoded),len(all_decoded),'decoded conform mismatch')

aac=audio(OUT,'copy');pcm=audio(OUT,'pcm_s16le');assert aac==audio(BASE,'copy') and pcm==audio(BASE,'pcm_s16le')
sp.run(['ffmpeg','-nostdin','-xerror','-v','error','-threads','3','-i',str(OUT),'-f','null','-'],check=True)
report={'master_sha256':sha(OUT),'master_bytes':OUT.stat().st_size,'frames':F,'fps':24,'duration_s':F/24,'original_copy_packets':unchanged,'original_bridge_frames':bridges,'patch_frames':sum(r['end']-r['start'] for r in spec),'aac':aac,'pcm':pcm,'exact_timeline_conform':True,'packet_header_changes_on_keyframes':len(changed_packet_headers),'decoded_frames_match_all_segments':True,'full_decode':'PASS','parts':records,'source':str(BASE)}
assert unchanged+bridges+report['patch_frames']==F
(ROOT/'conform-verification.json').write_text(json.dumps(report,indent=2))
print({k:v for k,v in report.items() if k not in ('parts','source')},flush=True)
