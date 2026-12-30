#!/usr/bin/env python3
"""Final film pair QC: decoded native masters, potential reframes, real caption fonts, and silent slots.
Does not certify artistic quality. Frame comparison flags near-exact copies; differences alone
do not establish direction. No network access, no speech/sound synthesis."""
from __future__ import annotations
import argparse
from fractions import Fraction
import io
import json
from pathlib import Path
import subprocess as sp
import wave
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
import houma_finish as q


def frame_comparisons(landscape,portrait):
    s=portrait.size; h=landscape.convert("L"); v=portrait.convert("L")
    fit=Image.Resampling.BILINEAR
    contained=ImageOps.contain(h,s,method=fit)
    boxed=Image.new("L",s,0);boxed.paste(contained,((s[0]-contained.width)//2,(s[1]-contained.height)//2))
    variants={"center_crop":ImageOps.fit(h,s,method=fit),"stretched":h.resize(s,fit),"letterboxed":boxed}
    def interior(i):
        # Ignore safe-title/caption bands. Look at picture, not lettering or barcodes.
        i=i.resize((84,150),Image.Resampling.BOX)
        return np.asarray(i,dtype=np.float32)[9:119,4:-4]
    ref=interior(v); results={}
    for key,im in variants.items():
        arr=interior(im); informative=bool(min(np.std(arr),np.std(ref))>7.0)
        mae=float(np.mean(np.abs(arr-ref))); cc=float(np.corrcoef(arr.flat,ref.flat)[0,1]) if informative else None
        results[key]={"mean_luma_difference_8bit":round(mae,3),"pearson_r":round(cc,5) if cc is not None else None,
                      "near_exact":bool(informative and mae<=3.5 and cc is not None and cc>=.990),"informative":informative}
    return results


def snap(path,seconds):
    p=sp.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-threads","1","-ss",f"{float(seconds):.8f}",
              "-i",str(path),"-map","0:v:0","-an","-sn","-dn","-frames:v","1","-vf","setsar=1",
              "-filter_threads","1","-c:v","png","-threads","1","-f","image2pipe","pipe:1"],capture_output=True)
    if p.returncode or len(p.stdout)==0: raise ValueError("could not sample display frame")
    with Image.open(io.BytesIO(p.stdout)) as im: return im.convert("RGB")


def check_kit(dest,frames,fps):
    expected=round(Fraction(48000*frames,1)/q.rat(fps))
    sheet=json.loads((dest/"cues.json").read_text(encoding="utf-8")); validations=[]
    manifest_ok=(sheet.get("video_frames")==frames and q.rat(sheet["fps"])==q.rat(fps) and
                 sheet.get("sample_rate")==48000 and sheet.get("sample_frames")==expected and
                 sheet.get("speech_generated") is False)
    cast=sorted(s["speaker"] for s in sheet.get("stems",[]))
    cues_ok=True
    try:
        q.check_cues(sheet.get("cues",[]),frames)
    except ValueError:
        cues_ok=False
    for s in sheet.get("stems",[]):
        fn=s.get("file",""); expected_name=f"VO_{str(s.get('speaker','')).upper()}_SILENT_SLOT.wav"
        if fn!=expected_name or s["speaker"] not in q.CAST:
            validations.append({"file":"(unrecognized filename)","ok":False});continue
        path=dest/fn
        with wave.open(str(path),"rb") as w:
            layout=w.getparams()
            n=0; silent=True
            while data:=w.readframes(32768): n+=len(data);silent &= data.strip(b"\x00")==b""
        verified_hash=q.digest(path)==s.get("sha256")
        validations.append({"file":fn,"samples":layout.nframes,"all_samples_zero":bool(silent),"matches_sha256":verified_hash,
                            "ok":(layout.nchannels,layout.sampwidth,layout.framerate,layout.nframes,layout.comptype)==(1,2,48000,expected,"NONE")
                            and n==2*expected and silent and verified_hash})
    return {"ok":manifest_ok and cues_ok and cast==sorted(q.CAST) and all(x["ok"] for x in validations),
            "manifest_ok":manifest_ok,"cue_windows_valid":cues_ok,"sample_frames":expected,"stems":validations}


def compare_native(h,v,n,fps,board_path=None):
    board_path=Path(board_path) if board_path else None
    # Three shorts require at least two informative, matching samples before flagging.
    chosen=sorted(set(min(n-1,max(0,int(n*x))) for x in (.08,.28,.51,.73,.91)))
    test=[]; thumbs=[]
    for f in chosen:
        a=snap(h,Fraction(f,1)/fps); b=snap(v,Fraction(f,1)/fps)
        test.append({"frame":f,"tests":frame_comparisons(a,b)})
        if board_path:
            a.thumbnail((448,252));b.thumbnail((142,252));thumbs.append((f,a,b))
    if board_path:
        board_path.parent.mkdir(parents=True,exist_ok=True)
        sheet=Image.new("RGB",(672,42+284*len(thumbs)),(23,25,27)); dr=ImageDraw.Draw(sheet)
        try: font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",17)
        except OSError: font=ImageFont.load_default(size=17)
        dr.text((12,9),"HORIZONTAL / VERTICAL · matched timeline samples",font=font,fill=(241,237,230))
        for i,(f,a,b) in enumerate(thumbs):
            y=42+284*i;dr.text((12,y),f"frame {f}  ·  {float(Fraction(f,1)/fps):.2f}s",font=font,fill=(190,190,189))
            sheet.paste(a,(12,y+23));sheet.paste(b,(485,y+23))
        sheet.save(board_path,quality=92,subsampling=0)
    copies=[]
    for kind in ("center_crop","stretched","letterboxed"):
        informative=[t["tests"][kind] for t in test if t["tests"][kind]["informative"]]
        if len(informative)>=2 and all(x["near_exact"] for x in informative): copies.append(kind)
    return {"samples":test,"likely_systematic_transform":copies,"ok":not copies,
        "qualification":"Flags possible mechanical reframing when all informative samples nearly match one simple transform. Negative result is not proof of good staging; also inspect the native frames."}


def verify_native_pair(h, v, frames, fps, board_path=None, *,
                       black_policy="fail", require_no_audio=False):
    """Require decoded native masters and the sampled framing comparison.

    A comparison alone cannot qualify dimensions, cadence or duration.
    Audio, if present, is decoded, but this remains a technical gate only.
    """
    fps = q.rat(fps)
    inputs = {
        mode: q.audit(path, expect=mode, frames=frames, fps=fps,
                      black_policy=black_policy, require_no_audio=require_no_audio)
        for mode, path in (("landscape", h), ("portrait", v))
    }
    valid = all(report["ok"] for report in inputs.values())
    framing = compare_native(h, v, frames, fps, board_path) if valid else {
        "ok": False, "reason": "native input audit failed; comparison not run"}
    return {"ok": valid and framing["ok"], "inputs": inputs, "native_framing": framing,
            "contract": "paired masters of one locked edit, same frame count/fps"}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--landscape",type=Path,required=True);p.add_argument("--portrait",type=Path,required=True)
    p.add_argument("--frames",type=int,required=True);p.add_argument("--fps",required=True)
    p.add_argument("--cues",type=Path,help="authored cue-array JSON or output cues.json");p.add_argument("--font",type=Path)
    p.add_argument("--recording-kit",type=Path);p.add_argument("--board",type=Path);p.add_argument("--json",type=Path,required=True)
    p.add_argument("--allow-authored-black",action="store_true");p.add_argument("--allow-audio",action="store_true")
    a=p.parse_args();n=a.frames;fps=q.rat(a.fps)
    if n<1:p.error("frames must be positive")
    if bool(a.cues)!=bool(a.font):p.error("--font and --cues must be supplied together")
    bpol="warn" if a.allow_authored_black else "fail"
    report=verify_native_pair(a.landscape,a.portrait,n,fps,a.board,
                              black_policy=bpol,require_no_audio=not a.allow_audio)
    if a.cues:
        cs=json.loads(a.cues.read_text(encoding="utf-8"));cs=cs["cues"] if isinstance(cs,dict) else cs
        cs=q.check_cues(cs,n)
        report["caption_font"]=q.caption_font(a.font,[c["text"] for c in cs])
    if a.recording_kit: report["recording_kit"]=check_kit(a.recording_kit,n,fps)
    report["ok"]=bool(all(x["ok"] for x in report["inputs"].values()) and all(report.get(k,{"ok":True})["ok"] for k in ("native_framing","caption_font","recording_kit")))
    a.json.parent.mkdir(parents=True,exist_ok=True)
    a.json.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("PASS (technical gates only)" if report["ok"] else "REVIEW: failed technical gate",a.json)
    return 0 if report["ok"] else 1


if __name__=="__main__": raise SystemExit(main())
