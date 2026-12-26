"""Opt-in, local-only regional temporal diagnostics for media intelligence.

The metrics propose evidence intervals for independent artistic review. They do not
infer anatomy, infer the cause of movement, assess audio or certify artistic quality.
No model, network, side-effectful output file or additional dependency beyond NumPy.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import signal
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

try:
    import numpy as np
except ImportError:
    np = None


# Bound memory and local block-search effort; explicit windows are encouraged.
MAX_REGIONS = 16
MAX_SOURCE_FRAMES = 100_000
MAX_REGION_FRAMES = 4096
MAX_FRAME_PIXELS = 16_777_216
MAX_ROI_PIXELS = 1_048_576
MAX_AREA_PIXELS = 65_536
MAX_FEATURE_COMPONENTS = 256
MAX_BLOCK_WORK_PER_PAIR = 32_000_000
# Fixed per-process deadlines; test override is private, not an untrusted config input.
_PROBE_DEADLINE_SECONDS = 180
_DECODE_DEADLINE_SECONDS = 180
# A known local video container only; never infer a potentially remote playlist.
DEMUXERS = {".mp4": "mov", ".mov": "mov", ".m4v": "mov", ".mkv": "matroska",
            ".webm": "matroska", ".avi": "avi"}
LIMITATIONS = [
    "All-frame pixel diagnostics, not continuous semantic viewing or audio listening.",
    "Patch shifts are bounded local block matches, not optical flow or anatomical landmarks; "
    "occlusion, texture, motion blur, paint, compression, scale or camera movement can change the metrics.",
    "A localized appearance residual may reveal a discontinuity even when estimated shift is zero. "
    "Ranks are review candidates, not validated defect thresholds.",
    "Area detector is palette/ROI-specific presumed white-feature continuity; "
    "blink, gaze, lighting and intended contour changes can trigger it.",
    "Expected event labels annotate evidence; they never suppress alerts. Declared cuts reset comparisons.",
    "Inspect actual entire scene, full body, faces and available audio independently; no artistic or release score.",
]


class DiagnosticError(ValueError):
    """Invalid config, missing media or incomplete/ambiguous decoding."""


def _fail(msg):
    raise DiagnosticError(msg)


def _keys(obj, allowed, required, name):
    if not isinstance(obj, dict):
        _fail(f"{name} must be an object")
    extra = set(obj) - set(allowed)
    missing = set(required) - set(obj)
    if extra:
        _fail(f"{name} has unknown keys: {', '.join(sorted(map(str, extra)))}")
    if missing:
        _fail(f"{name} missing keys: {', '.join(sorted(missing))}")


def _int(n, lo, hi, name):
    if isinstance(n, bool) or not isinstance(n, int) or not lo <= n <= hi:
        _fail(f"{name} must be an integer in [{lo}, {hi}]")
    return n


def _float(n, name):
    if isinstance(n, bool) or not isinstance(n, (int, float)):
        _fail(f"{name} must be a finite number")
    try:
        v = float(n)
    except (ValueError, OverflowError):
        _fail(f"{name} must be a finite number")
    if not math.isfinite(v):
        _fail(f"{name} must be a finite number")
    return v


def _window(obj, name, optional=True):
    frame = obj.get("frame_range")
    seconds = obj.get("time_range")
    if "frame_range" in obj and "time_range" in obj:
        _fail(f"{name} window must use either frame_range or time_range, not both")
    for key, value in (("frame_range", frame), ("time_range", seconds)):
        if key not in obj:
            continue
        if not isinstance(value, list) or len(value) != 2:
            _fail(f"{name} {key} must be a two-value half-open window")
        if key == "frame_range":
            a, b = [_int(x, 0, MAX_SOURCE_FRAMES, key) for x in value]
        else:
            a, b = [_float(x, key) for x in value]
        if b <= a:
            _fail(f"{name} {key} must have positive length")
        return ("frame" if key == "frame_range" else "time", a, b)
    if optional:
        return ("all", None, None)
    _fail(f"{name} expected event requires a window")


def _config(raw):
    _keys(raw, {"schema_version", "cuts_seconds", "regions"}, {"schema_version", "regions"}, "config")
    if type(raw["schema_version"]) is not int or raw["schema_version"] != 1:
        _fail("schema_version must be integer 1")
    cuts = raw.get("cuts_seconds", [])
    if not isinstance(cuts, list) or len(cuts) > MAX_SOURCE_FRAMES:
        _fail("cuts_seconds must be a bounded sorted list")
    cuts = [_float(t, "cuts_seconds") for t in cuts]
    if any(a >= b for a, b in zip(cuts, cuts[1:])):
        _fail("cuts_seconds must be strictly increasing")
    if not isinstance(raw["regions"], list) or not 1 <= len(raw["regions"]) <= MAX_REGIONS:
        _fail(f"regions must contain 1 to {MAX_REGIONS} entries")
    regions = []
    seen = set()
    total_block_work = 0
    for r in raw["regions"]:
        _keys(r, {"id", "roi", "downsample", "block_size", "search_radius", "frame_range",
                  "time_range", "area", "expected_events"}, {"id", "roi"}, "region")
        name = r["id"]
        if not isinstance(name, str) or not name or len(name) > 128 or not name.strip():
            _fail("region id must be a nonempty short string")
        if name in seen:
            _fail(f"duplicate region id {name!r}")
        seen.add(name)
        if not isinstance(r["roi"], list) or len(r["roi"]) != 4:
            _fail(f"{name} roi must be [x,y,width,height]")
        x, y, w, h = [_int(n, 0 if i < 2 else 1, MAX_FRAME_PIXELS, "roi") for i,n in enumerate(r["roi"])]
        if w * h > MAX_ROI_PIXELS:
            _fail(f"{name} roi exceeds {MAX_ROI_PIXELS} native pixels")
        ds = _int(r.get("downsample", 2), 1, 8, "downsample")
        bs = _int(r.get("block_size", 16), 4, 32, "block_size")
        sr = _int(r.get("search_radius", 8), 1, 16, "search_radius")
        if w % ds or h % ds or min(w//ds, h//ds) < bs:
            _fail(f"{name} roi dimensions must be divisible by downsample and contain a block")
        work = (w//ds//bs) * (h//ds//bs) * (2*sr+1)**2 * bs**2
        if work > MAX_BLOCK_WORK_PER_PAIR:
            _fail(f"{name} block search exceeds bounded work per frame pair")
        total_block_work += work
        area = r.get("area")
        if "area" in r:
            _keys(area, {"rgb_min", "max_red_minus_blue", "min_component_area",
                         "min_separation_x", "max_separation_y"},
                  {"rgb_min", "max_red_minus_blue", "min_component_area",
                   "min_separation_x", "max_separation_y"}, f"{name} area")
            if w*h > MAX_AREA_PIXELS:
                _fail(f"{name} area detector ROI exceeds {MAX_AREA_PIXELS} native pixels")
            if not isinstance(area["rgb_min"], list) or len(area["rgb_min"]) != 3:
                _fail(f"{name} area rgb_min must be a 3-integer list")
            area = {
                "rgb_min": [_int(v,0,255,"rgb_min") for v in area["rgb_min"]],
                "max_red_minus_blue": _int(area["max_red_minus_blue"], -255,255,"max_red_minus_blue"),
                "min_component_area": _int(area["min_component_area"],1,w*h,"min_component_area"),
                "min_separation_x": _int(area["min_separation_x"],0,w,"min_separation_x"),
                "max_separation_y": _int(area["max_separation_y"],0,h,"max_separation_y"),
            }
        events = r.get("expected_events", [])
        if not isinstance(events, list) or len(events) > 256:
            _fail(f"{name} expected_events must be a bounded list")
        parsed_events = []
        for e in events:
            _keys(e, {"label", "frame_range", "time_range"}, {"label"}, "expected event")
            if not isinstance(e["label"], str) or not e["label"].strip() or len(e["label"])>128:
                _fail("expected event label must be a short nonempty string")
            parsed_events.append({"label":e["label"],"window":_window(e,f"{name} event",False)})
        regions.append({"id":name,"roi":[x,y,w,h],"downsample":ds,"block_size":bs,
                        "search_radius":sr,"window":_window(r,name), "area":area,
                        "expected_events":parsed_events})
    if total_block_work > MAX_BLOCK_WORK_PER_PAIR:
        _fail("configured combined block-search work exceeds bound per frame pair")
    return cuts, regions


def _path(path):
    try:
        p = Path(path).resolve(strict=True)
    except (TypeError, ValueError, OSError, RuntimeError):
        _fail("expected an existing local video file")
    if not p.is_file() or p.suffix.lower() not in DEMUXERS:
        _fail("expected an existing local video file in a supported container (MP4/MOV/MKV/WebM/AVI)")
    return p, DEMUXERS[p.suffix.lower()]


def _hash(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _err_text(f):
    f.seek(0)
    return f.read(4096).decode("utf-8","replace").strip()



def _terminate(proc):
    """Stop our newly started process (and its POSIX process group, if any)."""
    try:
        if os.name == "posix":
            # This group belongs to the child created with start_new_session.
            # Killing the group also releases pipes inherited by a local wrapper.
            os.killpg(proc.pid, signal.SIGKILL)
        elif proc.poll() is None:
            proc.kill()
    except ProcessLookupError:
        pass


@contextmanager
def _watched_process(args, *, stderr, label, seconds):
    """Fixed monotonic wall deadline protects blocking read, readline and wait.
    
    The daemon timer kills only this subprocess, never the caller's process group.
    Join the timer before reaping/closing; the finally path overrides partial
    decoder errors with a clear timeout when expiry was the actual cause.
    """
    deadline = time.monotonic() + seconds
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=stderr,
                            start_new_session=(os.name == "posix"))
    expired = threading.Event()

    def expire():
        expired.set()
        _terminate(proc)

    timer = threading.Timer(max(0, deadline-time.monotonic()), expire)
    timer.daemon = True
    try:
        timer.start()
        yield proc
    finally:
        timer.cancel()
        if timer.ident is not None:
            timer.join()
        timed_out = expired.is_set() or time.monotonic() >= deadline
        if proc.poll() is None:
            _terminate(proc)
        try:
            # SIGKILL normally ends local media tools immediately. A stuck
            # kernel process cannot be made interruptible in Python; don't
            # hang cleanup forever if that exceptional condition occurs.
            proc.wait(timeout=5)
        finally:
            proc.stdout.close()
        if timed_out:
            _fail(f"{label} timed out after {seconds:g}s wall deadline; coverage is incomplete")


def _probe(p, demuxer, ffprobe):
    args = [ffprobe, "-v", "error", "-threads","2","-protocol_whitelist", "file,pipe",
            "-f",demuxer]
    # Metadata from first selected video stream; rotation needs a defined display
    # transform before a native-coordinate crop, so fail rather than guess.
    meta = subprocess.run([*args, "-select_streams","v:0", "-show_entries",
          "stream=width,height,nb_frames,duration,start_time,side_data_list:stream_tags=rotate:stream_side_data=rotation",
          "-of","json",str(p)],capture_output=True,text=True,timeout=45)
    if meta.returncode or meta.stderr.strip():
        _fail("ffprobe metadata failed: " + (meta.stderr.strip()[:500] or str(meta.returncode)))
    j = json.loads(meta.stdout)
    if len(j.get("streams", []))!=1:
        _fail("ffprobe found no selected video stream")
    s = j["streams"][0]
    w, h = s.get("width"), s.get("height")
    if type(w) is not int or type(h) is not int or min(w,h)<1 or w*h>MAX_FRAME_PIXELS:
        _fail("unsupported or unbounded video dimensions")
    rotation = [v.get("rotation",0) for v in s.get("side_data_list",[])]
    rotation += [s.get("tags",{}).get("rotate",0)]
    if any(float(v)%360 for v in rotation):
        _fail("nonzero stream rotation unsupported; declare coordinates on a normalized local video")
    declared = s.get("nb_frames")
    if declared not in (None,"N/A"):
        try:
            declared = int(declared)
        except (TypeError,ValueError):
            _fail("invalid declared frame count")
        if not 1<=declared<=MAX_SOURCE_FRAMES:
            _fail("declared frame count exceeds bound or is invalid")
    else:
        declared = None
    timestamps = []
    duration = None
    # ffprobe output is streamed and bounded; each line is exactly one frame
    # (extra side-data fields are ignored, never mistaken for timestamps).
    with tempfile.TemporaryFile() as stderr:
        with _watched_process([*args,"-select_streams","v:0","-show_frames","-show_entries",
             "frame=best_effort_timestamp_time,width,height,duration_time,pkt_duration_time",
             "-of","compact=p=0",str(p)],stderr=stderr,label="ffprobe frame scan",
             seconds=_PROBE_DEADLINE_SECONDS) as proc:
            while True:
                raw = proc.stdout.readline(8192)
                if not raw:
                    break
                if len(raw)>=8192 and not raw.endswith(b"\n"):
                    _fail("unbounded ffprobe frame metadata")
                if not raw.strip():
                    continue
                fields={}
                for token in raw.decode("utf-8","strict").strip().split("|"):
                    if "=" in token:
                        k,v=token.split("=",1);fields[k]=v
                try:
                    t=float(fields.get("best_effort_timestamp_time","nan"))
                except (ValueError,TypeError):
                    _fail("missing or invalid presentation timestamp")
                if not math.isfinite(t) or (timestamps and t<=timestamps[-1]):
                    _fail("missing, duplicate or non-monotone presentation timestamp")
                if fields.get("width")!=str(w) or fields.get("height")!=str(h):
                    _fail("inconsistent frame dimensions; native ROI coverage is ambiguous")
                timestamps.append(t)
                if len(timestamps)>MAX_SOURCE_FRAMES:
                    _fail("presentation frame count exceeds bound")
                try:
                    q=float(fields.get("duration_time",fields.get("pkt_duration_time","nan")))
                except (ValueError,TypeError):
                    q=math.nan
                duration=q if math.isfinite(q) and q>0 else None
            if proc.wait() or _err_text(stderr):
                _fail("ffprobe frame coverage failed: " + (_err_text(stderr)[:500] or str(proc.returncode)))
    if len(timestamps)<2:
        _fail("incomplete frame coverage: at least two presentation frames required")
    if declared is not None and len(timestamps)!=declared:
        _fail("incomplete frame coverage: probe count differs from declared stream frame count")
    stream_end = timestamps[-1] + duration if duration is not None else None
    # Frame duration is directly reported by ffprobe; only use container start+duration
    # for a range endpoint if it is valid and not earlier than the last observed PTS.
    if stream_end is None:
        try:
            p_end=float(s["start_time"])+float(s["duration"])
            if math.isfinite(p_end) and p_end>=timestamps[-1]:
                stream_end=p_end
        except (ValueError,TypeError,KeyError):
            pass
    return int(w),int(h),timestamps,stream_end,declared


def _indices(window, times, stream_end, name, cap=MAX_REGION_FRAMES):
    from bisect import bisect_left
    typ,a,b = window
    if typ=="all":
        lo,hi=0,len(times)
    elif typ=="frame":
        if a<0 or b>len(times):
            _fail(f"{name} incomplete frame coverage for requested frame window")
        lo,hi=a,b
    else:
        if a<times[0]-1e-6 or (b>times[-1] and (stream_end is None or b>stream_end+1e-6)):
            _fail(f"{name} incomplete time coverage for requested time window")
        lo,hi=bisect_left(times,a),bisect_left(times,b)
    if not 1<=hi-lo<=cap:
        _fail(f"{name} window contains no frames or exceeds analysis bound {cap}")
    return lo,hi


def _labels(region, frame):
    return [e["label"] for e in region["expected_events"] if e["indices"][0]<=frame<e["indices"][1]]


def _components(mask, minimum):
    """4-connected run-length union-find; inexpensive on solid/white areas."""
    roots=[]
    stats=[]
    def new(area, xsum, ysum):
        r=len(roots);roots.append(r);stats.append([area,xsum,ysum]);return r
    def find(a):
        while roots[a]!=a:
            roots[a]=roots[roots[a]];a=roots[a]
        return a
    def union(a,b):
        a=find(a);b=find(b)
        if a==b:return
        if stats[a][0]<stats[b][0]:a,b=b,a
        roots[b]=a;stats[a]=[x+y for x,y in zip(stats[a],stats[b])]
    previous=[]
    for y,row in enumerate(mask):
        edges=np.flatnonzero(np.diff(np.concatenate(([False],row,[False])).astype(np.int8)))
        current=[];i=0
        for lo,hi in zip(edges[::2],edges[1::2]):
            lo,hi=int(lo),int(hi)
            n=hi-lo;v=new(n,n*(lo+hi-1)/2,n*y);current.append((lo,hi,v))
            while i<len(previous) and previous[i][1]<=lo:i+=1
            j=i
            while j<len(previous) and previous[j][0]<hi:
                if previous[j][1]>lo:union(v,previous[j][2])
                j+=1
        previous=current
    return [dict(area=area,x=xsum/area,y=ysum/area)
            for i,(area,xsum,ysum) in enumerate(stats) if roots[i]==i and area>=minimum]


def _area(native, area):
    r,g,b=native[:,:,0],native[:,:,1],native[:,:,2]
    lo=area["rgb_min"]
    mask=(r>=lo[0])&(g>=lo[1])&(b>=lo[2])&(r.astype(np.int16)-b.astype(np.int16)<=area["max_red_minus_blue"])
    comps=_components(mask,area["min_component_area"])
    # A dense arbitrary texture cannot be interpreted as a pair of eyes and
    # would make pair enumeration unbounded. Request a tighter, calibrated ROI.
    if len(comps)>MAX_FEATURE_COMPONENTS:
        _fail("area detector: excessive feature components; narrow or recalibrate the ROI")
    pairs=[(a,b) for a in comps for b in comps
           if b["x"]-a["x"]>area["min_separation_x"] and abs(b["y"]-a["y"])<=area["max_separation_y"]]
    far=max((p[1]["area"] for p in pairs),default=0)
    return {"presumed_far_present":bool(pairs),"far_area_px":int(far),"substantial_components":len(comps)}


def _sample(frame, region):
    """Retain only small ROI and bounded search halo, native area evaluated before reduction."""
    x,y,w,h=region["roi"];ds=region["downsample"];sr=region["search_radius"]
    H,W=frame.shape[:2]
    l=min(sr, x//ds);t=min(sr,y//ds)
    r=min(sr,(W-(x+w))//ds);b=min(sr,(H-(y+h))//ds)
    # Native crop contains defined ROI plus actual existing pixels in search halo;
    # do not pad or invent edge pixels.
    crop=frame[y-t*ds:y+h+b*ds,x-l*ds:x+w+r*ds]
    if ds>1:
        sh=crop.shape
        small=np.rint(crop.reshape(sh[0]//ds,ds,sh[1]//ds,ds,3).mean(axis=(1,3))).astype(np.uint8)
    else:
        small=crop.copy()
    roi=small[t:t+h//ds,l:l+w//ds]
    # Only small luminance is floating point. No full-frame numpy state.
    gray=small[:,:,0].astype(np.float32)*.299+small[:,:,1].astype(np.float32)*.587+small[:,:,2].astype(np.float32)*.114
    return {"roi":roi.copy(),"gray":gray, "offset":(l,t), "area":_area(frame[y:y+h,x:x+w],region["area"]) if region["area"] else None}


def _pair(prev, cur, region):
    """Texture-gated local exhaustive block match. Native displacement; residual luma units."""
    d=np.abs(cur["roi"].astype(np.int16)-prev["roi"].astype(np.int16)).max(axis=2)
    g1,g2=prev["gray"],cur["gray"];l,t=cur["offset"]
    H,W=d.shape;bs=region["block_size"];sr=region["search_radius"];ds=region["downsample"]
    shifts=[];residuals=[];boundary=0;considered=0;skipped_edges=0
    for y in range(t,t+H-bs+1,bs):
        for x in range(l,l+W-bs+1,bs):
            if x-sr<0 or y-sr<0 or x+bs+sr>g2.shape[1] or y+bs+sr>g2.shape[0]:
                skipped_edges+=1;continue
            p=g1[y:y+bs,x:x+bs];q=g2[y:y+bs,x:x+bs]
            considered+=1
            if p.std()<5 or abs(p-q).mean()<2:
                continue
            sw=np.lib.stride_tricks.sliding_window_view(g2[y-sr:y+bs+sr,x-sr:x+bs+sr],(bs,bs))
            # Float32 subtraction and abs bounded by config work limits.
            cost=np.abs(sw-p).mean(axis=(2,3))
            best=float(cost.min())
            # Prefer smaller shift where equally good; a flat disappearance can
            # produce an ambiguous optimum, and is not observed physical travel.
            candidates=np.argwhere(np.isclose(cost,best,rtol=0.0,atol=1e-7))
            j,i=min(candidates,key=lambda a: (int(a[0]-sr)**2+int(a[1]-sr)**2,int(a[0]),int(a[1])))
            dx,dy=int(i)-sr,int(j)-sr
            shifts.append(math.hypot(dx,dy)*ds);residuals.append(best)
            boundary+=int(abs(dx)==sr or abs(dy)==sr)
    def percent(a,q):return float(np.percentile(a,q)) if a else None
    return {"maxchannel_mae":float(d.mean()),"changed_frac_gt20":float(np.mean(d>20)),
            "changed_frac_gt50":float(np.mean(d>50)),"considered_patches":considered,
            "skipped_edge_patches":skipped_edges,"matched_patches":len(shifts),"boundary_hits":boundary,
            "displacement_max_px":float(max(shifts)) if shifts else None,
            "displacement_p90_px":percent(shifts,90),"residual_max":float(max(residuals)) if residuals else None,
            "residual_p90":percent(residuals,90),
            "match_status":"measured" if shifts else "insufficient_changed_texture"}


def _region_finish(r):
    rows=r["transitions"]
    if not rows:
        _fail(f"{r['id']} has no comparable adjacent pairs after windows/cuts")
    if len(rows)+r["cut_skips"]!=r["indices"][1]-r["indices"][0]-1:
        _fail(f"{r['id']} incomplete adjacent-pair coverage")
    top={}
    for key in ("residual_p90","residual_max","displacement_max_px","changed_frac_gt20","maxchannel_mae"):
        valid=[row for row in rows if row[key] is not None]
        ranked=sorted(valid,key=lambda row:(-row[key],row["frame"]))[:8]
        top[key]={"valid_pairs":len(valid),"median":float(np.median([row[key] for row in valid])) if valid else None,
                  "candidates":[{"rank":1+sum(v[key]>row[key] for v in valid),"frame":row["frame"],
                    "previous_frame":row["previous_frame"],"time_s":row["time_s"],"previous_time_s":row["previous_time_s"],
                    "value":row[key],"expected_labels":row["expected_labels"]} for row in ranked]}
    return {"id":r["id"],"roi_native":r["roi"],"window":list(r["window"]),"downsample":r["downsample"],
            "block_size":r["block_size"],"search_radius":r["search_radius"],"area_config":r["area"],
            "expected_events":[{"label":e["label"],"window":list(e["window"])} for e in r["expected_events"]],
            "frames_in_window":r["indices"][1]-r["indices"][0],"cut_skips":r["cut_skips"],
            "transitions":rows,"area_events":r["area_events"],"top_transitions":top}


def _decode(p,demuxer,w,h,times,cuts,regions,ffmpeg):
    from bisect import bisect_right
    nbytes=w*h*3
    with tempfile.TemporaryFile() as stderr:
        with _watched_process([ffmpeg,"-nostdin","-v","error","-xerror","-threads","2",
               "-filter_threads","1","-protocol_whitelist","file,pipe","-f",demuxer,
               "-noautorotate","-i",str(p),"-map","0:v:0","-an","-sn","-dn",
               "-fps_mode","passthrough","-pix_fmt","rgb24","-f","rawvideo","-"],
               stderr=stderr,label="ffmpeg RGB decode",seconds=_DECODE_DEADLINE_SECONDS) as proc:
            decoded=0
            for n,t in enumerate(times):
                raw=proc.stdout.read(nbytes)
                if len(raw)!=nbytes:
                    _fail(f"incomplete frame coverage: expected frame {n}, decoded {decoded} complete frames")
                frame=np.frombuffer(raw,dtype=np.uint8).reshape(h,w,3)
                decoded+=1
                segment=bisect_right(cuts,t)
                for r in regions:
                    a,b=r["indices"]
                    if not a<=n<b:
                        r["prev"]=None
                        continue
                    cur=_sample(frame,r);prev=r.get("prev")
                    if prev is not None:
                        if r["segment"]!=segment:
                            r["cut_skips"]+=1
                        else:
                            labels=_labels(r,n)
                            metrics=_pair(prev,cur,r)
                            metrics.update(frame=n,previous_frame=n-1,time_s=t,previous_time_s=times[n-1],expected_labels=labels)
                            if r["area"]:
                                metrics["area"]=cur["area"]
                                metrics["previous_area"]=prev["area"]
                                if cur["area"]["presumed_far_present"]!=prev["area"]["presumed_far_present"]:
                                    r["area_events"].append({"frame":n,"previous_frame":n-1,"time_s":t,
                                          "previous_time_s":times[n-1],"expected_labels":labels,
                                          "previous_far_area_px":prev["area"]["far_area_px"],"far_area_px":cur["area"]["far_area_px"],
                                          "previous_presumed_present":prev["area"]["presumed_far_present"],
                                          "presumed_present":cur["area"]["presumed_far_present"]})
                            r["transitions"].append(metrics)
                    r["prev"]=cur;r["segment"]=segment
            if proc.stdout.read(1):
                _fail("incomplete frame coverage: decoder produced more frames/bytes than timestamp probe")
            if proc.wait() or _err_text(stderr):
                _fail("decoder coverage failed: " + (_err_text(stderr)[:500] or str(proc.returncode)))
    return decoded


def analyze_video(path, config, *, ffmpeg="ffmpeg", ffprobe="ffprobe") -> dict:
    """Analyze bounded region windows on a real local clip, using actual presentation timestamps.

    Configuration schema version 1 documented in temporal-regions.example.json and
    TEMPORAL-REGIONS.md. Invalid or ambiguous/incomplete inputs return status=error with
    no region results. This API has no pass/fail artistic score or remote/model access.
    Coordinates are native encoded RGB after rejecting nonzero orientation metadata;
    timestamps are ffprobe best-effort presentation timestamps (not assumed FPS).
    """
    error_base={"schema_version":1,"status":"error","regions":[],"limitations":LIMITATIONS.copy()}
    try:
        cuts,regions=_config(config)
        p,demuxer=_path(path)
        if np is None:
            _fail("NumPy not installed; optional temporal regions unavailable")
        previous_stat=p.stat();digest=_hash(p)
        w,h,times,stream_end,declared=_probe(p,demuxer,ffprobe)
        for r in regions:
            x,y,rw,rh=r["roi"]
            if x+rw>w or y+rh>h:
                _fail(f"{r['id']} roi lies outside native image {w}x{h}")
            r["indices"]=_indices(r["window"],times,stream_end,r["id"])
            for e in r["expected_events"]:
                e["indices"]=_indices(e["window"],times,stream_end,"expected event",MAX_SOURCE_FRAMES)
            r.update(prev=None,cut_skips=0,transitions=[],area_events=[])
        if cuts and (cuts[0]<times[0]-1e-6 or cuts[-1]>(stream_end if stream_end is not None else times[-1])+1e-6):
            _fail("cut outside established presentation coverage")
        decoded=_decode(p,demuxer,w,h,times,cuts,regions,ffmpeg)
        after=p.stat()
        if (previous_stat.st_size,previous_stat.st_mtime_ns,previous_stat.st_ino)!=(after.st_size,after.st_mtime_ns,after.st_ino):
            _fail("local source changed during analysis; coverage is not reproducible")
        data=[_region_finish(r) for r in regions]
        return {"schema_version":1,"status":"complete","source_sha256":digest,"source_size":after.st_size,
                "coverage":{"decoded_frames":decoded,"probed_frames":len(times),"declared_frames":declared,
                            "dimensions":[w,h],"first_pts_s":times[0],"last_pts_s":times[-1],
                            "stream_end_s":stream_end,"pts_source":"ffprobe best_effort_timestamp_time; display-order decoder passthrough",
                            "frame_count_match":decoded==len(times)},
                "cuts_seconds":cuts,"regions":data,"limitations":LIMITATIONS.copy()}
    except (DiagnosticError,OSError,subprocess.SubprocessError,UnicodeError,ValueError,TypeError,OverflowError,KeyError) as exc:
        return {**error_base,"error":str(exc)[:800]}
