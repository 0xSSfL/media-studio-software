#!/usr/bin/env python3
"""edit.json spine: reproducible render. Segments + scoreboard/ledger cards + loudnorm.
Motion route decision: ffmpeg drawtext cards (zero-dep, RAM-light) default;
Remotion/GSAP/Hyperframes reserved for animated title cards only if card needs motion.
Rules baked: native fps (no fps filter), -14 LUFS, white text no yellow, cards corners only."""
import argparse, json, subprocess, sys

def esc(s): return s.replace("\\","\\\\").replace(":","\\:").replace("'","\\'").replace("%","\\%")

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("edit"); ap.add_argument("--out",required=True)
    a=ap.parse_args(); e=json.load(open(a.edit)); src=e["src"]
    inputs=[]; filters=[]; labels=[]
    for i,seg in enumerate(e["segments"]):
        inputs += ["-ss",str(seg["in"]),"-t",str(seg["out"]-seg["in"]),"-i",src]
        v=f"[{i}:v]setsar=1"
        if seg.get("card"):
            c=seg["card"]
            import tempfile,os
            tf=tempfile.NamedTemporaryFile("w",suffix=".txt",delete=False)
            tf.write("\n".join(c["lines"])); tf.close()
            v+=(f",drawtext=textfile='{tf.name}':fontsize=44:fontcolor=white:borderw=3:bordercolor=black"
                f":box=1:boxcolor=black@0.55:boxborderw=18:x=w-tw-40:y=40:line_spacing=10"
                f":enable='between(t,{c.get('from',0)},{c.get('to',4)})'")
        if seg.get("label"):
            v+=(f",drawtext=text='{esc(seg['label'])}':fontsize=54:fontcolor=white:borderw=3:bordercolor=black"
                f":box=1:boxcolor=black@0.55:boxborderw=16:x=40:y=h-th-40:enable='between(t,0,3)'")
        filters.append(v+f"[v{i}]"); filters.append(f"[{i}:a]aresample=48000[a{i}]")
        labels.append(f"[v{i}][a{i}]")
    n=len(e["segments"])
    filters.append("".join(labels)+f"concat=n={n}:v=1:a=1[vcat][acat]")
    filters.append("[acat]loudnorm=I=-14:TP=-0.5:LRA=11,aresample=48000[aout]")
    cmd=["ffmpeg","-y","-v","error",*inputs,"-filter_complex",";".join(filters),
         "-map","[vcat]","-map","[aout]","-c:v","libx264","-crf","18","-preset","veryfast",
         "-c:a","aac","-b:a","160k","-movflags","+faststart",a.out]
    print("segments",n,"->",a.out); r=subprocess.run(cmd)
    if r.returncode: sys.exit(r.returncode)
    # two-pass loudnorm: measure, then linear correction, video stream-copy
    import re
    m=subprocess.run(["ffmpeg","-i",a.out,"-vn","-af",
      "loudnorm=I=-14:TP=-0.5:LRA=11:print_format=json","-f","null","-"],
      capture_output=True,text=True).stderr
    g=lambda k: re.search(rf'"{k}"\s*:\s*"([\d.-]+)"',m).group(1)
    af=(f"loudnorm=I=-14:TP=-0.5:LRA=11:measured_I={g('input_i')}:measured_TP={g('input_tp')}"
        f":measured_LRA={g('input_lra')}:measured_thresh={g('input_thresh')}"
        f":offset={g('target_offset')}:linear=true,aresample=48000")
    tmp=a.out+".tmp.mp4"
    r=subprocess.run(["ffmpeg","-y","-v","error","-i",a.out,"-c:v","copy","-af",af,
                      "-c:a","aac","-b:a","160k","-movflags","+faststart",tmp])
    if r.returncode==0:
        import os; os.replace(tmp,a.out); print("two-pass loudnorm done")
if __name__=="__main__": main()
