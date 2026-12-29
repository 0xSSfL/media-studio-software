from pathlib import Path
import subprocess as sub,json,hashlib,math
def command(*args):return sub.check_output(args)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pcm(p,n):
 return command('ffmpeg','-v','error','-i',p,'-vn','-af',f'atrim=end_sample={n}','-f','hash','-hash','sha256','-').decode().strip()
def aac(p):
 return command('ffmpeg','-v','error','-i',p,'-vn','-c:a','copy','-f','hash','-hash','sha256','-').decode().strip()
def inspect(p,n):
 probe=json.loads(command('ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height,r_frame_rate,time_base,nb_frames,duration:packet=pts','-of','json',p))
 s=probe['streams'][0]
 assert int(s['nb_frames'])==n and s['r_frame_rate']=='24/1'
 assert sorted(int(q['pts']) for q in probe['packets'])==[k*512 for k in range(n)]
 command('ffmpeg','-xerror','-v','error','-threads','3','-i',p,'-f','null','-')
 return dict(sha256=sha(p),bytes=Path(p).stat().st_size,**s)
main='Houma-Invitation-Continuity.mp4'
before='input.mp4'
assert sha(before)=='64b029d38493fafcd2c590479b141b8251e80d1c986cd87a7f727179fe8b0c8a'
proof={'source_sha256':sha(before),'files':{},'note':'Graphic mouth apertures use existing envelope. Contact metrics measure 2D anchors only.'}
for name,n in [(main,5106),('Houma-Opening-Chair.mp4',960),('Opening-Compare.mp4',960),('Houma-Street-Compare.mp4',2146)]:
 proof['files'][name]=inspect(name,n)
 if n!=2146:
  h=pcm(name,n*2000);assert h==pcm(before,n*2000)
  proof['files'][name]['matched_s16_pcm']=h
assert aac(main)==aac(before)
proof['aac_stream_matched']=aac(main)
locks=json.load(open('locks.json'))
assert len(locks)==163
cues=[]
for i,offset in enumerate([0,2280,4378],1):
 path='timing.json' if i==1 else f'../astra-revision/day/output/S0{i}-timeline.json'
 for q in json.load(open(path))['cues']:
  z=locks[len(cues)]
  assert z['id']==q['id'] and z['frame']==offset+q.get('start_frame',q.get('start_f')) and z['wav_hash']==q.get('source_sha256',q.get('sha256'))
  cues.append(z)
proof['direct_cue_matches']=len(cues)
def rows(pat):
 return sorted(sum([json.load(open(p)) for p in Path('.').glob(pat)],[]),key=lambda x:x.get('frame12',x.get('f')))
w=rows('frames/receipt-*.json');assert len(w)==480
assert math.dist(w[137]['phone_wrist'],[204,469])<.01
assert math.dist(w[252]['grips']['right'],[1021,437])<.01
proof['phone_and_shirt']=dict(pickup_wrist=w[137]['phone_wrist'],first_grip=w[252]['grips']['right'])
for k,n,lo in [(2,1490,608),(3,554,102)]:
 r=rows(f'day/{k}-*.json')
 assert [x['f'] for x in r]==list(range(lo,lo+n))
 for key in ['bike_grip_error','rail_error','residual','other']:
  vals=[x[key] for x in r if x.get(key)!=None]
  if vals:proof[key]={'drawings':len(vals),'max_pixels':max(vals)}
 if k==2:
  assert proof['bike_grip_error']['drawings']==1402
  for actor in ['ankles','amin']:
   vals=[x[actor] for x in r if 696<=x['f']<1993]
   proof['ankle_drift_'+actor]=max(math.dist(v[side],vals[0][side]) for v in vals for side in ['left','right'])
proof['ranges_24fps_half_open']=[[0,960],[2888,4378],[4480,5034]]
Path('verification.json').write_text(json.dumps(proof,indent=2))
print(json.dumps(proof,indent=2))
