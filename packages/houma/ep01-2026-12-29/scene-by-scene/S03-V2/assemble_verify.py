#!/usr/bin/env python3
"""Assemble two independently rendered S03 picture segments and approved audio.
Re-uses encoded packets; verifies decoded frames, every packet hash and timestamp."""
import pathlib,sys,json,subprocess,hashlib,tempfile
from fractions import Fraction
P=pathlib.Path(__file__).resolve().parent
bus,arrival,audio,out=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:5])
def run(*args):return subprocess.check_output(list(map(str,args)))
def probe(p,sel):return json.loads(run("ffprobe","-v","error","-select_streams",sel,"-show_streams","-show_packets","-show_data_hash","sha256","-of","json",p))
def sha(p):return hashlib.file_digest(open(p,"rb"),"sha256").hexdigest()
v1,v2,a=probe(bus,"v:0"),probe(arrival,"v:0"),probe(audio,"a:0")
for x,n in [(v1,656),(v2,72)]:
 s=x["streams"][0]
 assert (s["width"],s["height"],s["avg_frame_rate"])==(1280,720,"24/1"),s
 assert s["codec_name"]=="h264" and len(x["packets"])==n
 assert sorted(Fraction(int(p["pts"]))*Fraction(s["time_base"]) for p in x["packets"])==[Fraction(i,24) for i in range(n)]
assert Fraction(a["streams"][0]["time_base"])*int(a["streams"][0]["duration_ts"])==Fraction(728,24)
with tempfile.TemporaryDirectory(dir=P) as td:
 t=pathlib.Path(td); (t/"concat.txt").write_text("file '"+str(bus)+"'\nfile '"+str(arrival)+"'\n")
 subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(t/"concat.txt"),"-c","copy",str(t/"picture.mp4")],check=True)
 subprocess.run(["ffmpeg","-v","error","-y","-i",str(t/"picture.mp4"),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-c","copy","-movie_timescale","48000","-movflags","+faststart",str(out)],check=True)
v,b=probe(out,"v:0"),probe(out,"a:0")
assert len(v["packets"])==728 and len(b["packets"])==len(a["packets"])
assert Fraction(v["streams"][0]["time_base"])*int(v["streams"][0]["duration_ts"])==Fraction(728,24)
assert sorted(Fraction(int(p["pts"]))*Fraction(v["streams"][0]["time_base"]) for p in v["packets"])==[Fraction(i,24) for i in range(728)]
assert Fraction(b["streams"][0]["time_base"])*int(b["streams"][0]["duration_ts"])==Fraction(728,24)
eq=lambda a,b:[p["data_hash"] for p in a]==[p["data_hash"] for p in b]
assert eq(a["packets"],b["packets"])
# Concat can insert in-band SPS at segment start; compare decoded pixels exactly even if packet changed.
def frames(p):
 return [x.split(",")[-1].strip() for x in run("ffmpeg","-v","error","-xerror","-threads","2","-i",p,"-map","0:v:0","-f","framemd5","-").decode().splitlines() if x and not x.startswith("#")]
f1,f2,f=frames(bus),frames(arrival),frames(out)
assert len(f)==728 and f==f1+f2
subprocess.run(["ffmpeg","-v","error","-xerror","-threads","2","-i",str(out),"-f","null","-"],check=True)
for n in [0,1,100,101,102,168,240,486,510,540,584,612,640,655,656,680,710,727]:
 subprocess.run(["ffmpeg","-v","error","-xerror","-ss",f"{n/24:.8f}","-i",str(out),"-frames:v","1","-an","-f","null","-"],check=True)
r={"result":"PASS","video_frames":len(f),"duration_seconds":728/24,"audio_samples":int(b["streams"][0]["duration_ts"]),"picture_decoded_hashes_exact":True,"audio_packets_exact":True,"picture_packets_exact":eq(v1["packets"]+v2["packets"],v["packets"]),"seeks_passed":18,"input_sha256":{"bus":sha(bus),"arrival":sha(arrival),"audio":sha(audio)},"final_sha256":sha(out),"size":out.stat().st_size}
(P/"S03-AV-RECEIPT.json").write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2))
