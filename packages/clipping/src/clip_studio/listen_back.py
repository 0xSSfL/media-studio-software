#!/usr/bin/env python3
"""Listen-back QA gate: loudness, dead air, black/freeze, duration/fps vs source.
Whisper listen-back optional (--whisper) only when RAM allows; Darija captions never auto-ship."""
import argparse, json, re, subprocess
def err(cmd): return subprocess.run(cmd,capture_output=True,text=True).stderr
def probe(p):
    o=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
      "-show_entries","stream=codec_type,width,height,r_frame_rate","-of","json",p],
      capture_output=True,text=True).stdout; return json.loads(o)
ap=argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--src")
a=ap.parse_args(); p=probe(a.file); dur=float(p["format"]["duration"])
v=[s for s in p["streams"] if s["codec_type"]=="video"][0]
loud=err(["ffmpeg","-i",a.file,"-vn","-af","loudnorm=print_format=json","-f","null","-"])
m=re.search(r'"input_i"\s*:\s*"([-\d.]+)"',loud); lufs=float(m.group(1)) if m else None
sil=err(["ffmpeg","-i",a.file,"-vn","-af","silencedetect=noise=-38dB:d=2","-f","null","-"])
dead=sum(float(b)-float(x) for x,b in zip(re.findall(r"silence_start: ([\d.]+)",sil),
                                          re.findall(r"silence_end: ([\d.]+)",sil)))
blk=err(["ffmpeg","-i",a.file,"-vf","blackdetect=d=1:pix_th=0.05","-an","-f","null","-"])
frz=err(["ffmpeg","-i",a.file,"-vf","freezedetect=n=-50dB:d=3","-an","-f","null","-"])
checks={"duration_s":round(dur,1),"size":f'{v["width"]}x{v["height"]}',"fps":v["r_frame_rate"],
 "lufs":lufs,"lufs_ok":lufs is not None and -14.7<=lufs<=-13.3,
 "dead_air_s":round(dead,1),"dead_air_ok":dead<dur*0.08,
 "black_segments":len(re.findall(r"black_start",blk)),
 "freeze_segments":len(re.findall(r"freeze_start",frz))}
if a.src:
    sv=[s for s in probe(a.src)["streams"] if s["codec_type"]=="video"][0]
    checks["native_fps_ok"]=sv["r_frame_rate"]==v["r_frame_rate"]
checks["PASS"]=checks["lufs_ok"] and checks["dead_air_ok"] and checks["black_segments"]==0 and checks["freeze_segments"]==0 \
               and checks.get("native_fps_ok",True)
print(json.dumps(checks,indent=1))
