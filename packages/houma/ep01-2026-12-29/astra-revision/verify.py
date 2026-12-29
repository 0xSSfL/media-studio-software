import json,subprocess as sp,hashlib,math
from pathlib import Path as P
from collections import Counter
def sha(b):return hashlib.sha256(b).hexdigest()
def run(*args):return sp.check_output(args)
def probe(file):
 a=json.loads(run('ffprobe','-v','error','-select_streams','v','-show_packets','-show_entries','packet=pts,dts,duration,data_hash','-show_data_hash','sha256','-of','json',str(file)))['packets']
 assert all(int(v['pts'])==i*512 and int(v['dts'])==i*512 and int(v['duration'])==512 for i,v in enumerate(a))
 return [p['data_hash'] for p in a]
def stream(f,decode=False):
 return run('ffmpeg','-v','error','-i',str(f),'-map','0:a:0','-c:a','pcm_s16le' if decode else 'copy','-f','hash','-hash','sha256','-').decode().strip()
base=P('master.mp4');file=P('Houma-EP01-Invitation-Master.mp4')
assert sha(base.read_bytes())=='ffdf64a7064e77a3af4f0e9be69e75087ceb15a95d088b033b01ce37354e981a'
v=probe(file);orig=probe(base);assert len(v)==len(orig)==19256
print('same tail',sum(a==b for a,b in zip(v[5106:],orig[5106:])),flush=True)
assert v[5106:]==orig[5106:]
streams=[stream(f)for f in [base,file,'prior.mp4']];print('AAC',streams,flush=True);assert streams[0]==streams[1]
pcm=stream(file,True);assert pcm==stream(base,True)
cues=[];start=0
for i in range(1,12):
 f=P('timing.json' if i==1 else f'../day-scenes/output/S{i:02}-timeline.json' if i<7 else '../evening-scenes/production/timeline.json')
 r=json.load(open(f))
 if i>=7:r=r[str(i)]
 for c in r['cues']:
  sf=c.get('start_frame',c.get('start_f'));cues.append(dict(id=c['id'],scene=i,frame=start+sf,wav_hash=c.get('source_sha256',c.get('sha256'))))
 start+=r['frames']
assert start==19256 and [q['id'] for q in cues]==[f'D{i:03}'for i in range(1,164)]
P('locks.json').write_text(json.dumps(cues,indent=2))
frames={r['frame12']:r for p in P('frames').glob('receipt*.json') for r in json.load(open(p))};assert len(frames)==1140
checks={}
for i,k,p,desc in [(136,'left',(204,469),'phone before lift'),(253,'left',(832,431),'folded garment'),(378,'left',(864,597),'left ankle'),(392,'right',(950,597),'right ankle'),(398,'right',(989,594),'key ring'),(417,'right',(1021,530),'bag handle')]:
 row=frames[i];q=row['phone_wrist'] if i==136 else row['ankles' if 'ankle' in desc else 'grips'][k]
 checks[desc]=[2*i,list(q),math.dist(p,q)]
assert max(v[-1] for v in checks.values())<.1
ds=[r for p in sorted(P('day').glob('*.json')) for r in json.load(open(p))]
assert len(ds)==2826
g=[q for q in ds if q.get('bike_grip_error')!=None]
bus=[q for q in ds if q.get('shared')]
out=dict(file=str(file),sha256=sha(file.read_bytes()),frames=len(v),fps=24,exact_pts_step='512/12288',duration=len(v)/24,picture_packets_unchanged_from_5106=len(v)-5106,source_audio_stream=streams[0],prior_review_audio_stream=streams[2],decoded_pcm16_hash=pcm,cues=len(cues),contacts=checks,bicycle_after_contact=[len(g),max(r['bike_grip_error'] for r in g)],parcel_shared=[len(bus),max(max(r['residual'],r['other'])for r in bus)],gait_max_target_residual_px=max(q['target_error'] for r in ds for q in r['gait']),gait_order_crossed=sum(q['screen_crossed'] for r in ds for q in r['gait']))
print(out,flush=True)
P('validation.json').write_text(json.dumps(out,indent=2))
