#!/usr/bin/env python3
"""Mux a single native 720p scene with the exact approved scene audio, without re-encoding."""
import pathlib,sys,json,subprocess,hashlib
from fractions import Fraction
P=pathlib.Path(__file__).resolve().parent
picture,audio,out=map(lambda p:pathlib.Path(p).resolve(),sys.argv[1:4])
N=int(sys.argv[4]); FPS=24; A=N*2000
def run(*args):return subprocess.check_output(list(map(str,args)))
def probe(f,sel):return json.loads(run("ffprobe","-v","error","-select_streams",sel,"-show_streams","-show_packets","-show_data_hash","sha256","-of","json",f))
def sha(p):return hashlib.file_digest(open(p,"rb"),"sha256").hexdigest()
def verify_v(x):
 s=x["streams"][0]
 assert (s["width"],s["height"],s["avg_frame_rate"],s["codec_name"])==(1280,720,"24/1","h264")
 assert len(x["packets"])==N
 assert Fraction(s["time_base"])*int(s["duration_ts"])==Fraction(N,FPS)
 assert sorted(Fraction(int(p["pts"]))*Fraction(s["time_base"]) for p in x["packets"])==[Fraction(i,FPS) for i in range(N)]
def verify_a(x):
 s=x["streams"][0];assert s["time_base"]=="1/48000" and int(s["duration_ts"])==A and s["sample_rate"]=="48000" and s["channels"]==2
v,a=probe(picture,"v:0"),probe(audio,"a:0");verify_v(v);verify_a(a)
subprocess.run(["ffmpeg","-v","error","-y","-i",str(picture),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-c","copy","-movie_timescale","48000","-movflags","+faststart",str(out)],check=True)
w,b=probe(out,"v:0"),probe(out,"a:0");verify_v(w);verify_a(b)
def pkts(x):return [p["data_hash"] for p in x["packets"]]
assert pkts(a)==pkts(b) and pkts(v)==pkts(w)
def frames(f):return [l.split(",")[-1].strip() for l in run("ffmpeg","-v","error","-xerror","-threads","2","-i",f,"-map","0:v:0","-f","framemd5","-").decode().splitlines() if l and not l.startswith("#")]
f1,f2=frames(picture),frames(out)
assert len(f1)==N and f1==f2
subprocess.run(["ffmpeg","-v","error","-xerror","-threads","2","-i",str(out),"-f","null","-"],check=True)
checks=sorted(set([0,1,60,86,210,326,327,368,400,469,568,649,738,811,842,898,958,994,1102,1167,1176,1246,1258,N-9,N-1]))
for n in checks:subprocess.run(["ffmpeg","-v","error","-xerror","-ss",f"{n/FPS:.8f}","-i",str(out),"-frames:v","1","-an","-f","null","-"],check=True)
r={"result":"PASS","frames":N,"duration_seconds":N/FPS,"audio_samples":A,"picture_decoded_hashes_exact":True,"audio_packets_exact":True,"picture_packets_exact":True,"seeks_passed":len(checks),"input_sha256":{"picture":sha(picture),"audio":sha(audio)},"final_sha256":sha(out),"size":out.stat().st_size}
(P/"S06-AV-RECEIPT.json").write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2))
