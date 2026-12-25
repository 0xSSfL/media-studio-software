#!/usr/bin/env python3
"""Lossless, in-order concatenation for fixed-cadence, independently encoded Houma picture chunks.
Excluded audio is an error, never removed silently. No publishing/overwriting. Full-decode the result.
"""
import argparse, json, os, shutil, subprocess as sp, tempfile
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
import houma_finish as q


def join(files,output,profile,fps,expected):
    fps=q.rat(fps);output=Path(output); size=q.NATIVE[profile]
    if output.exists():raise FileExistsError(output)
    if not files or expected<1:raise ValueError("need positive frames and at least one ordered chunk")
    if len({Path(f).resolve() for f in files})!=len(files):raise ValueError("same source chunk listed twice")
    output.parent.mkdir(parents=True,exist_ok=True); meta=[];first=None
    with tempfile.TemporaryDirectory(prefix=".houma-concat-",dir=output.parent) as temp:
        temp=Path(temp);listing=["ffconcat version 1.0"]
        for i,path in enumerate(map(Path,files)):
            streams=q.probe(path)["streams"]
            if len(streams)!=1:raise ValueError(f"{path.name}: expected a silent, single-picture chunk")
            v=streams[0]
            if (v.get("width"),v.get("height"))!=size or v.get("codec_name")!="h264" or v.get("pix_fmt")!="yuv420p" or q.rat(v.get("avg_frame_rate","0/0"))!=fps:
                raise ValueError(f"{path.name}: raster, codec or rate does not match the locked edit")
            ex=json.loads(sp.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_data",
                                            "-show_entries","stream=extradata,profile,level,time_base,sample_aspect_ratio,color_space,color_range,color_transfer,color_primaries",
                                            "-of","json",str(path)],text=True))["streams"][0]
            if not ex.get("extradata"):raise ValueError(f"{path.name}: cannot qualify decoder config")
            if first is not None and first!=ex:raise ValueError(f"{path.name}: codec config differs, return to the source render")
            first=ex;n=int(v["nb_frames"])
            if n<1:raise ValueError(f"{path.name}: no declared video frames")
            stub=f"part-{i:05}.mp4";dst=temp/stub
            try:os.link(path,dst)
            except OSError:shutil.copyfile(path,dst)
            with localcontext() as ctx:
                ctx.prec=30;dt=Decimal(n*fps.denominator)/Decimal(fps.numerator)
            listing.extend((f"file {stub}",f"duration {dt:.12f}"))
            meta.append({"order":i,"file":path.name,"frames":n,"sha256":q.digest(path)})
        if sum(m["frames"] for m in meta)!=expected:raise ValueError("sum of actual declared chunks != expected master frames")
        (temp/"inputs.ffconcat").write_text("\n".join(listing)+"\n",encoding="ascii")
        staging=temp/"master.mp4";ts=Fraction(first["time_base"])
        cmd=["ffmpeg","-nostdin","-v","error","-xerror","-f","concat","-safe","1","-i",str(temp/"inputs.ffconcat"),"-map","0:v:0",
             "-an","-c:v","copy","-map_metadata","-1","-movflags","+faststart"]
        if ts.numerator==1:cmd+=["-video_track_timescale",str(ts.denominator)]
        sp.run(cmd+["-f","mp4",str(staging)],check=True)
        r=q.audit(staging,expect=profile,fps=fps,frames=expected,require_no_audio=True)
        if not r["ok"]:raise ValueError("stream-copy join failed full QC: "+str([c for c in r["checks"] if c["status"]=="fail"]))
        os.link(staging,output)
    r["file"]=output.name;r["ordered_chunks"]=meta;r["picture_join"]="stream copy; video not reencoded"
    return r


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("chunks",type=Path,nargs="+",help="in explicit chronological order")
    ap.add_argument("--profile",choices=q.NATIVE,required=True);ap.add_argument("--fps",required=True);ap.add_argument("--frames",type=int,required=True)
    ap.add_argument("--output",type=Path,required=True);ap.add_argument("--json",type=Path,required=True)
    a=ap.parse_args();r=join(a.chunks,a.output,a.profile,a.fps,a.frames)
    a.json.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Joined",len(r["ordered_chunks"]),"chunks; decoded and verified",r["video"]["decoded_frames"],"frames.")
if __name__=="__main__":main()
