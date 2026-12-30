#!/usr/bin/env python3
"""Breakdown: fuse scene cuts + audio energy/silence + chat velocity into ranked windows.
Clean-room smart-clipping analysis. RAM-light: 320px/5fps decode, stdlib+numpy only."""
import argparse, json, re, subprocess, sys
import numpy as np

def run(cmd): return subprocess.run(cmd, capture_output=True, text=True).stderr

def scene_cuts(src, start, dur, thresh=0.35):
    err = run(["ffmpeg","-v","info","-ss",str(start),"-t",str(dur),"-i",src,
      "-vf",f"fps=5,scale=320:180,select='gt(scene,{thresh})',metadata=print",
      "-an","-f","null","-"])
    return [round(float(m),2) for m in re.findall(r"pts_time:([\d.]+)", err)]

def audio_profile(src, start, dur):
    # per-second RMS via astats metadata
    err = run(["ffmpeg","-v","info","-ss",str(start),"-t",str(dur),"-i",src,
      "-vn","-af","aresample=16000,asetnsamples=n=16000,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level",
      "-f","null","-"])
    rms = [float(m) for m in re.findall(r"RMS_level=(-?[\d.]+|-inf)", err.replace("-inf","-90"))]
    sil = run(["ffmpeg","-v","info","-ss",str(start),"-t",str(dur),"-i",src,
      "-vn","-af","silencedetect=noise=-38dB:d=1.2","-f","null","-"])
    silences = [(round(float(a),2), round(float(b),2)) for a,b in
                zip(re.findall(r"silence_start: ([\d.]+)", sil), re.findall(r"silence_end: ([\d.]+)", sil))]
    return rms, silences

def chat_velocity(path, vod_offset):
    """chat_full_30s.jsonl: {off,n,msgs} 30s buckets, capped 25/sample (saturates at peak)."""
    out = {}
    if not path: return out
    for line in open(path):
        d = json.loads(line); out[d["off"]-vod_offset] = d["n"]
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("--start",type=float,default=0)
    ap.add_argument("--dur",type=float,default=600); ap.add_argument("--chat")
    ap.add_argument("--chat-vod-offset",type=float,default=0,help="VOD seconds where src t=0 sits")
    ap.add_argument("--out",default="breakdown.json"); a = ap.parse_args()
    cuts = scene_cuts(a.src,a.start,a.dur)
    rms, silences = audio_profile(a.src,a.start,a.dur)
    chat = chat_velocity(a.chat, a.chat_vod_offset + a.start)
    rms = np.array(rms or [-90.0]); med = float(np.median(rms))
    # score 10s windows: audio energy above median + scene density + chat bucket
    wins = []
    for t in range(0,int(a.dur)-10,10):
        seg = rms[t:t+10]; energy = float(np.mean(seg)-med) if len(seg) else 0
        density = sum(1 for c in cuts if t<=c<t+10)
        chatn = max([v for k,v in chat.items() if t-30<=k<t+10], default=0)
        score = round(energy*0.6 + density*0.8 + chatn*0.25,2)
        wins.append({"t":a.start+t,"score":score,"energy_db":round(energy,1),
                     "scene_cuts":density,"chat_msgs_30s":chatn})
    wins.sort(key=lambda w:-w["score"])
    picked=[]
    for w in wins:  # NMS: suppress neighbours within 30s
        if all(abs(w["t"]-p["t"])>=30 for p in picked): picked.append(w)
    wins=picked
    doc = {"src":a.src,"start":a.start,"dur":a.dur,"scene_cuts":len(cuts),
           "cuts_per_min":round(len(cuts)/(a.dur/60),2),"median_rms_db":round(med,1),
           "silences":silences,"silence_total_s":round(sum(b-x for x,b in silences),1),
           "top_windows":wins[:15],
           "note":"chat capped 25/sample saturates at peak; energy/scene/chat fusion is prefilter, editorial judgement decides"}
    json.dump(doc, open(a.out,"w"), indent=1)
    print(json.dumps({k:doc[k] for k in ("scene_cuts","cuts_per_min","median_rms_db","silence_total_s")}))
    for w in wins[:10]: print(w)
if __name__=="__main__": main()
