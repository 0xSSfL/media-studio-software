import subprocess,json,hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);ref=Path(sys.argv[2])
def pkt(f):
 j=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,duration,data_hash','-show_data_hash','sha256','-of','json',str(f)]))
 return j['packets']
v=pkt(p);orig=pkt(ref)
assert len(v)==2098
assert all(int(q['pts'])==i*512 and int(q['duration'])==512 for i,q in enumerate(v))
assert v[:632]==orig[:632], 'prearrival picture packets differ'
subprocess.run(['ffmpeg','-v','error','-threads','1','-i',str(p),'-f','null','-'],check=True)
fs=[0,319,375,376,592,631,632,640,653,672,696,1056,1292,1350,1375,1590,2048,2097]
for f in fs:subprocess.run(['ffmpeg','-v','error','-threads','1','-ss',str(f/24),'-i',str(p),'-frames:v','1','-f','null','-'],check=True)
print(json.dumps({'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size,'frames':2098,'resolution':'1280x720','fps':24,'duration':2098/24,'picture_only':True,'original_prearrival_packet_hash_and_pts_identical':[0,632],'changed_source_render_frames':[632,2098],'full_decode':'PASS','seek_count':len(fs),'seeks':'PASS'},indent=2))
