#!/usr/bin/env python3
"""Houma's offline picture finish: exact raster encoding, decode QA and empty VO kit.

No network, speech or score generation. Frame windows are picture editorial decisions,
not measured audio timings. Dependencies: ffprobe/ffmpeg, Pillow; FontTools for font QA.
"""
from __future__ import annotations
import argparse
import csv
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
import unicodedata
import wave
from collections.abc import Iterable

NATIVE = {"landscape": (1920,1080), "portrait": (1080,1920)}
CAST = ("amin","souad","hassan","taher")
SAMPLE_RATE = 48000


def rat(x):
    q = Fraction(str(x))
    if not 0 < q <= 240:
        raise ValueError("fps must be in (0,240]")
    return q


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda:f.read(1024*1024), b""): h.update(block)
    return h.hexdigest()


def probe(path):
    out = sp.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],
                 text=True, capture_output=True)
    if out.returncode: raise ValueError("ffprobe failed: "+out.stderr.strip()[:1000])
    return json.loads(out.stdout)


def audit(path, *, expect=None, frames=None, fps=None, black_policy="warn", require_no_audio=False):
    """Decode each video frame and all audio. 'ok' means passes chosen checks, not a creative verdict."""
    path=Path(path)
    if expect not in (None,*NATIVE): raise ValueError("unknown native format")
    if frames is not None and (type(frames) is not int or frames < 1): raise ValueError("invalid expected frame count")
    if black_policy not in ("warn","fail"): raise ValueError("black policy must be warn or fail")
    source = probe(path)
    videos=[s for s in source["streams"] if s["codec_type"]=="video" and not s.get("disposition",{}).get("attached_pic")]
    if not videos: raise ValueError("no picture video stream")
    v=videos[0]; a=[s for s in source["streams"] if s["codec_type"]=="audio"]
    w,h=v["width"],v["height"]; declared=int(v["nb_frames"]) if v.get("nb_frames","").isdigit() else None
    rate=v.get("avg_frame_rate","0/0")
    try: clock=rat(rate)
    except (ZeroDivisionError,ValueError): clock=None
    dur=float(v["duration"]) if v.get("duration") not in (None,"N/A") else None
    sar=v.get("sample_aspect_ratio")
    rot=float(next((s["rotation"] for s in v.get("side_data_list",[]) if "rotation" in s),v.get("tags",{}).get("rotate",0)))%360
    # Progress on stdout exposes output frames in passthrough mode; -xerror refuses damaged samples.
    opts=["ffmpeg","-nostdin","-hide_banner","-nostats","-v","info","-xerror","-threads","1","-i",str(path),
          "-map","0:"+str(v["index"]),"-vf","blackdetect=d=0:pic_th=0.995:pix_th=0.055,vfrdet",
          "-map","0:a?","-af","astats=metadata=0:measure_perchannel=none:measure_overall=Peak_level+RMS_level",
          "-fps_mode:v","passthrough","-filter_threads","1","-threads","1","-progress","pipe:1","-f","null","-"]
    d=sp.run(opts,text=True,capture_output=True)
    nums=re.findall(r"(?m)^frame=\s*(\d+)\s*$",d.stdout); count=int(nums[-1]) if nums else None
    closes=d.returncode==0 and "progress=end" in d.stdout and count not in (None,0)
    checks=[]
    def check(name,status,detail):
        checks.append({"name":name,"status":status,"detail":str(detail)})
    check("full_decode","pass" if closes else "fail",f"{count} frames decoded, exit {d.returncode}")
    if not closes: check("decoder_message","fail",d.stderr[-1400:])
    check("picture_track","pass" if len(videos)==1 else "fail",len(videos))
    if declared is None: check("container_frame_count","not_checked","no container frame count declared")
    else: check("container_frame_count","pass" if declared==count else "fail",f"{declared} declared / {count} decoded")
    if frames is not None:
        check("requested_frame_count","pass" if count==frames else "fail",f"{count} / requested {frames}")
    if fps is not None:
        target=rat(fps)
        check("requested_fps","pass" if target==clock else "fail",f"{rate} / requested {target}")
    if dur is not None and dur>0 and count is not None and clock:
        err=abs(float(Fraction(count)/clock)-dur)
        check("picture_duration","pass" if err <= .51/float(clock) else "fail",f"{dur:.6f}s; frame-clock error {err:.6f}s")
    else:
        check("picture_duration","not_checked","no usable video duration, count or rate")
    # vfrdet reports false VFR on fractional-frame integer clocks, e.g. alternating 41/42ms.
    # Check packet PTS on the exact tick grid; B-frame packet decode order is not display order.
    pk=sp.run(["ffprobe","-v","error","-select_streams",str(v["index"]),"-show_entries","packet=pts",
               "-of","csv=p=0",str(path)],text=True,capture_output=True)
    rows=[x.strip() for x in pk.stdout.splitlines() if x.strip()]
    pts=sorted(int(x) for x in rows if re.fullmatch(r"-?\d+",x))
    tick=Fraction(v.get("time_base","1/1"))
    if pk.returncode==0 and clock and count and len(pts)==count and tick>0:
        start=pts[0]
        # Multiply through to avoid repeated fraction arithmetic/rational drift.
        nt,dt=(1/(clock*tick)).as_integer_ratio()
        dev=max(abs((p-start)*dt-i*nt) for i,p in enumerate(pts))/dt
        uniform=dev<=1 and len(pts)==len(set(pts))
        check("constant_display_cadence","pass" if uniform else "fail" if expect or fps else "warn",
              f"max displayed timestamp deviation {dev:.5f} ticks; clock {tick}s/tick")
    else:
        check("constant_display_cadence","fail" if expect else "not_checked",
              f"{len(pts)} readable packet timestamps / {count} decoded frames")
    if expect:
        check("encoded_raster","pass" if (w,h)==NATIVE[expect] else "fail",f"{w}x{h} / expected {NATIVE[expect]}")
        check("square_pixels","pass" if sar=="1:1" else "warn" if sar in (None,"N/A") else "fail",
              sar if sar else "unspecified, usually decoded as square pixels")
        check("rotation","pass" if rot==0 else "fail",rot)
        check("delivery_codec","pass" if (v["codec_name"],v.get("pix_fmt"))==("h264","yuv420p") else "fail",
              f"{v['codec_name']} {v.get('pix_fmt')}")
    if require_no_audio:
        check("silent_picture_master","pass" if not a else "fail",f"{len(a)} audio streams; this master requires zero")
    pat=r"black_start:([\d.eE+-]+) black_end:([\d.eE+-]+) black_duration:([\d.eE+-]+)"
    blacks=[dict(start_s=float(x),end_s=float(y),reported_duration_s=float(z)) for x,y,z in re.findall(pat,d.stderr)]
    check("near_black_picture","pass" if not blacks else black_policy,
          f"{len(blacks)} intervals; 99.5% of frame below 5.5% luma. Review intentional black manually.")
    levels=re.findall(r"Peak level dB: ([^\s]+)",d.stderr)
    rms=re.findall(r"RMS level dB: ([^\s]+)",d.stderr)
    # When several audio streams exist summary log order is not an ordering guarantee.
    audio=[{k:s.get(k) for k in ("index","codec_name","channels","sample_rate","duration")} for s in a]
    return {"file":path.name,"sha256":digest(path),"bytes":path.stat().st_size,
            "ok":not any(c["status"]=="fail" for c in checks),
            "video":{"codec":v["codec_name"],"pixel_format":v.get("pix_fmt"),"average_fps":rate,"duration_s":dur,
                     "declared_frames":declared,"decoded_frames":count,"tags":{k:v.get(k) for k in
                       ("color_range","color_space","color_transfer","color_primaries")}},
            "display":{"width":w,"height":h,"sample_aspect_ratio":sar,"rotation_degrees":rot},
            "audio_streams":audio,"audio_levels":{"peak_db_reported":levels,"rms_db_reported":rms,
              "note":"Measures signal, not its content; no claim of spoken dialogue."},
            "black_intervals":blacks,"checks":checks,
            "remains_visual_review":["Native shot design cannot be inferred from pixels or MP4 metadata alone.",
              "Authored captions require frame-safe RTL and actual rendered glyph review.","Performance/comedy quality is not an automatic QA result."]}


def caption_font(path, lines):
    """Cmap & shaped ink preflight for supplied caption text, not OCR of baked video."""
    from fontTools.ttLib import TTFont
    from PIL import ImageFont, features
    path=Path(path); lines=list(lines)
    with TTFont(str(path),lazy=True) as ft: cmap=ft.getBestCmap() or {}
    visible={c for line in lines for c in line if not c.isspace() and unicodedata.category(c)!="Cf"}
    missing=[{"code":f"U+{ord(c):04X}","character":c,"name":unicodedata.name(c,"UNKNOWN")} for c in sorted(visible) if ord(c) not in cmap or cmap[ord(c)]==".notdef"]
    raqm=features.check("raqm"); shaped=[]
    if raqm:
        f=ImageFont.truetype(str(path),size=52,layout_engine=ImageFont.Layout.RAQM)
        for s in lines:
            if not s.strip(): continue
            bbox=f.getbbox(s,direction="rtl",language="ar")
            shaped.append(bool(bbox and bbox[2]>bbox[0] and bbox[3]>bbox[1]))
    return {"font":path.name,"font_sha256":digest(path),"lines":len(lines),"unique_printing_chars":len(visible),
            "pillow_raqm":raqm,"missing":missing,"all_lines_have_shaped_ink":bool(shaped) and all(shaped),
            "ok":not missing and bool(visible) and raqm and bool(shaped) and all(shaped),
            "note":"Text cmap + RAQM shaped ink only; does not prove all baked captions are readable or correctly contextualized."}


def encode_frames(output, imgs: Iterable, size, fps, expected_frames:int, *, crf=17,preset="fast"):
    """Encode as native RGB24; no audio, resizing, cropping, padding or rotation. No overwrite.
    Expects independent original image staging for each format. Atomic link-on-success.
    """
    size=tuple(size); fps=rat(fps); output=Path(output)
    if size not in NATIVE.values(): raise ValueError(f"must render one of {list(NATIVE.values())} natively")
    if type(expected_frames) is not int or expected_frames<1: raise ValueError("expected_frames must be positive")
    if not 0<=int(crf)<=51: raise ValueError("invalid CRF")
    if preset not in ("ultrafast","superfast","veryfast","faster","fast","medium","slow","slower","veryslow"): raise ValueError("invalid x264 preset")
    if output.exists(): raise FileExistsError(str(output))
    output.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix=".houma-render-",suffix=".mp4",dir=output.parent);os.close(fd)
    tmp=Path(name); n=0; p=None
    try:
        with tempfile.TemporaryFile() as err:
            cmd=["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
             "-video_size",f"{size[0]}x{size[1]}","-framerate",str(fps),"-i","pipe:0","-map","0:v:0","-map_metadata","-1","-an",
             "-filter_threads","1","-vf","scale=iw:ih:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1",
             "-color_primaries","bt709","-color_trc","iec61966-2-1","-colorspace","bt709","-color_range","tv",
             "-c:v","libx264","-threads","2","-x264-params","threads=2:lookahead_threads=1:sliced_threads=0",
             "-preset",preset,"-crf",str(crf),"-fps_mode","cfr","-movflags","+faststart","-f","mp4",str(tmp)]
            p=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=err)
            try:
                for img in imgs:
                    if img.size != size or img.mode!="RGB":
                        raise ValueError(f"frame {n}: expected RGB {size}, received {img.mode} {img.size}; compose the native frame before encoding")
                    if n>=expected_frames: raise ValueError("renderer supplied extra frames")
                    p.stdin.write(img.tobytes()); n+=1
                if n!=expected_frames: raise ValueError(f"expected {expected_frames} frames, got {n}")
                p.stdin.close()
                if p.wait()!=0:
                    err.seek(0); raise RuntimeError("ffmpeg: "+err.read().decode(errors="replace")[-2000:])
            except BaseException:
                if p.poll() is None: p.terminate()
                try: p.stdin.close()
                except BrokenPipeError: pass
                p.wait()
                raise
        os.link(tmp,output)
    finally:
        tmp.unlink(missing_ok=True)
    return {"file":str(output),"frames":n,"fps":str(fps),"size":list(size),"sha256":digest(output)}


def check_cues(cues,frames):
    """Accept only scene-/phrase-level input; absent timing stays null. Out is exclusive."""
    result=[]; seen=set()
    for i,c in enumerate(cues):
        if not isinstance(c,dict): raise ValueError(f"cue {i} must be an object")
        name=c.get("speaker"); cid=c.get("id"); text=c.get("text")
        if name not in CAST or not isinstance(cid,str) or not cid or cid in seen or not isinstance(text,str) or not text.strip():
            raise ValueError(f"cue {i} needs unique id, canon cast shortname, and actual script text")
        b,e=c.get("in_frame"),c.get("out_frame")
        if (b is not None or e is not None) and not (type(b) is int and type(e) is int and 0<=b<e<=frames):
            raise ValueError(f"invalid frame window in cue {cid}")
        seen.add(cid)
        result.append({"id":cid,"speaker":name,"text":text,"in_frame":b,"out_frame":e,"timing_source":
            "authored_picture_window_not_voice_alignment" if b is not None else "not_timed",
            "recorded_audio":False,"phoneme_alignment":None})
    return result


def stem_kit(dest,frames,fps,cues):
    dest=Path(dest);fps=rat(fps)
    if type(frames) is not int or frames<1: raise ValueError("positive frame count required")
    cleaned=check_cues(cues,frames); samples=round(Fraction(SAMPLE_RATE*frames,1)/fps)
    if samples<1 or samples>0x7ffffff0: raise ValueError("duration is outside PCM16 WAV range")
    if dest.exists(): raise FileExistsError(str(dest))
    dest.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".houma-kit-",dir=dest.parent))
    try:
        stems=[]; block=bytes(2*min(32768,samples))
        for s in CAST:
            fn=f"VO_{s.upper()}_SILENT_SLOT.wav"
            with wave.open(str(stage/fn),"wb") as w:
                w.setnchannels(1);w.setsampwidth(2);w.setframerate(SAMPLE_RATE)
                left=samples
                while left:
                    amount=min(len(block)//2,left);w.writeframesraw(block[:amount*2]);left-=amount
            stems.append({"speaker":s,"file":fn,"status":"silent_placeholder","sha256":digest(stage/fn)})
        sheet={"format":"houma-vo-slots/1","fps":str(fps),"video_frames":frames,"sample_rate":SAMPLE_RATE,"sample_frames":samples,
               "timeline":"Frame 0 and sample 0 share origin. out_frame is exclusive; round to nearest 48 kHz sample.",
               "voice_provider_if_later_authorized":"ElevenLabs","speech_generated":False,"stems":stems,"cues":cleaned}
        (stage/"cues.json").write_text(json.dumps(sheet,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        with (stage/"recording_cues.csv").open("w",newline="",encoding="utf-8-sig") as f:
            fields=["id","speaker","in_frame","out_frame","text","timing_source"]
            w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader();w.writerows(cleaned)
        os.rename(stage,dest)
    finally:
        if stage.exists(): shutil.rmtree(stage)
    return sheet


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    cmd=p.add_subparsers(dest="action",required=True)
    ap=cmd.add_parser("audit",help="full decode, actual PTS, signal/black intervals, optional delivery spec")
    ap.add_argument("mp4",type=Path,nargs="+"); ap.add_argument("--expect",choices=(*NATIVE,"auto"));ap.add_argument("--frames",type=int);ap.add_argument("--fps")
    ap.add_argument("--black-policy",choices=("warn","fail"),default="warn");ap.add_argument("--no-audio",action="store_true")
    ap.add_argument("--json",type=Path)
    ep=cmd.add_parser("encode",help="encoded silent master from lossless independent native frames")
    ep.add_argument("frames_dir",type=Path);ep.add_argument("output",type=Path);ep.add_argument("--profile",choices=NATIVE,required=True)
    ep.add_argument("--fps",required=True);ep.add_argument("--frames",type=int,required=True)
    ep.add_argument("--prefix",default="frame-");ep.add_argument("--digits",type=int,default=6);ep.add_argument("--first",type=int,default=0)
    ep.add_argument("--crf",type=int,default=17);ep.add_argument("--preset",default="fast")
    cp=cmd.add_parser("glyphs",help="prove character coverage/renderability; not OCR or visual QA")
    cp.add_argument("font",type=Path);cp.add_argument("text",type=Path,help="UTF-8 caption lines, or JSON cue array [{'text':...}]");cp.add_argument("--json",type=Path)
    st=cmd.add_parser("slots",help="silent 48 kHz mono PCM per character, cue CSV/JSON; zero external use")
    st.add_argument("output_dir",type=Path);st.add_argument("--fps",required=True);st.add_argument("--frames",type=int,required=True)
    st.add_argument("--cues",type=Path,help="UTF-8 JSON array of {id,speaker,text,in_frame?,out_frame?}; input is not transcript alignment")
    z=p.parse_args(argv)
    if z.action=="audit":
        reports=[]
        for path in z.mp4:
            try:
                mode=z.expect
                if mode=="auto":
                    vv=next(s for s in probe(path)["streams"] if s["codec_type"]=="video" and not s.get("disposition",{}).get("attached_pic"))
                    mode="landscape" if vv["width"]>=vv["height"] else "portrait"
                reports.append(audit(path,expect=mode,frames=z.frames,fps=z.fps,black_policy=z.black_policy,require_no_audio=z.no_audio))
            except (OSError,ValueError,StopIteration,sp.SubprocessError) as error:
                reports.append({"file":str(path.name),"ok":False,"error":str(error)})
        out={"tool":"houma-finish/1","ok":all(r["ok"] for r in reports),"files":reports}
    elif z.action=="glyphs":
        data=z.text.read_text(encoding="utf-8")
        if z.text.suffix.lower()==".json":
            data=json.loads(data); data=data["cues"] if isinstance(data,dict) else data
            lines=[x["text"] for x in data]
        else: lines=data.splitlines()
        out=caption_font(z.font,lines)
    elif z.action=="encode":
        from PIL import Image
        if z.frames<1 or z.digits<1 or z.digits>10 or z.first<0 or "/" in z.prefix or "\\" in z.prefix: raise ValueError("invalid frame naming")
        expected=[z.frames_dir/f"{z.prefix}{z.first+i:0{z.digits}d}.png" for i in range(z.frames)]
        found={f for f in z.frames_dir.glob("*.png") if re.fullmatch(re.escape(z.prefix)+rf"[0-9]{{{z.digits}}}\.png",f.name)}
        if set(expected)!=found: raise ValueError(f"expected a gapless {len(expected)}-frame sequence; {len(found)} filenames matched")
        def images():
            for path in expected:
                with Image.open(path) as im: yield im
        out=encode_frames(z.output,images(),NATIVE[z.profile],z.fps,z.frames,crf=z.crf,preset=z.preset)
        out["ok"]=True
    else:
        cs=json.loads(z.cues.read_text(encoding="utf-8")) if z.cues else []
        out=stem_kit(z.output_dir,z.frames,z.fps,cs);out={k:v for k,v in out.items() if k not in ("cues","stems")}
        out["ok"]=True;out["directory"]=str(z.output_dir);out["cues"]=len(cs)
    report=json.dumps(out,ensure_ascii=False,indent=2)+"\n"
    if getattr(z,"json",None): z.json.write_text(report,encoding="utf-8")
    else: print(report,end="")
    return 0 if out["ok"] else 1


if __name__=="__main__":
    try: raise SystemExit(main())
    except (FileNotFoundError,FileExistsError,ValueError,sp.SubprocessError) as e:
        print(f"houma-finish: {e}",file=sys.stderr);raise SystemExit(2)
