"""Opt-in local expected-take and coarse rendered-mouth timing diagnostics.

No semantic listening, ASR, phoneme recognition, identity or quality verdict.
Paths refer only to local authorized media; reference paths are relative to the
input media directory and confined there. Hashes identify reference *files*.
"""
import hashlib
import json
import math
import re
import subprocess
from fractions import Fraction
from pathlib import Path

try:
    import numpy as np
except ImportError:  # opt-in, the original QA runner can still run without NumPy
    np = None

ANALYSIS_SR = 16000
MAX_MEDIA_S = 600
MAX_REF_S = 30
MAX_MEDIA_BYTES = 2 * 1024**3
MAX_REF_BYTES = 64 * 1024**2
FORMAT_WHITELIST = 'mov,mp4,m4a,3gp,3g2,mj2,mp3,wav,matroska,webm,ogg,flac,aac,avi'
LOCAL_OPTIONS = ['-protocol_whitelist', 'file,pipe', '-format_whitelist', FORMAT_WHITELIST]
MEASUREMENT_LIMIT = ('Waveform correlation and fixed-ROI mouth/activity correlation '
                     'are coarse diagnostics; no native audio perception, phoneme, '
                     'pronunciation, speaker identity, intelligibility, or artistic verdict.')
MIN_NCC = .75
MIN_PEAK_GAP = .06

class TimelineError(Exception):
    pass


def _number(x, name, lo, hi):
    if type(x) not in (int, float) or not lo <= x <= hi or not math.isfinite(x):
        raise ValueError(f'{name} must be finite in [{lo}, {hi}]')
    return float(x)


def _int(x, name, lo, hi):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError(f'{name} must be an integer in [{lo}, {hi}]')
    return x


def _keys(row, required, optional=()):
    if not isinstance(row, dict) or not set(required) <= row.keys() or set(row)-set(required)-set(optional):
        raise ValueError(f'expected keys {sorted(required)}; optional {sorted(optional)}')


def _filename(path):
    if not isinstance(path, (str, Path)):
        raise ValueError('local path required')
    s = str(path)
    if not s or '\0' in s or ':' in s or '\\' in s:
        raise ValueError('local path required; no URI/protocol')
    return Path(s)


def _relative_ref(root, value):
    if not isinstance(value, str):
        raise ValueError('reference path must be a relative string')
    p = _filename(value)
    if p.is_absolute() or '..' in p.parts or p == Path('.'):
        raise ValueError('reference path must stay within the input media directory')
    resolved = (root / p).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError('reference symlink escapes input media directory')
    return resolved


def _validate(config, root):
    _keys(config, (), ('references', 'mouth_regions'))
    references = config.get('references', [])
    regions = config.get('mouth_regions', [])
    if not isinstance(references, list) or not isinstance(regions, list):
        raise ValueError('references and mouth_regions must be arrays')
    if len(references) > 64 or len(regions) > 16 or not (references or regions):
        raise ValueError('require 1–64 references and/or 1–16 mouth regions')
    refs, mouths, ids = [], [], set()
    for row in references:
        _keys(row, ('id', 'path', 'sha256', 'start_s'), ('search_s',))
        id_ = row['id']
        if not isinstance(id_, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}', id_) or id_ in ids:
            raise ValueError('reference/region IDs must be unique, 1–96 safe characters')
        ids.add(id_)
        sha = row['sha256']
        if not isinstance(sha, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', sha):
            raise ValueError('expected SHA-256 hex digest')
        refs.append({'id': id_, 'path': _relative_ref(root, row['path']),
                     'sha256': sha.lower(), 'start_s': _number(row['start_s'], 'start_s', 0, MAX_MEDIA_S),
                     'search_s': _number(row.get('search_s', .4), 'search_s', .02, 2)})
    for row in regions:
        _keys(row, ('id','start_s','end_s','width','height','fps','roi'),
              ('luma_threshold','max_lag_frames'))
        id_ = row['id']
        if not isinstance(id_, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}', id_) or id_ in ids:
            raise ValueError('reference/region IDs must be unique, 1–96 safe characters')
        ids.add(id_)
        start = _number(row['start_s'],'start_s',0,MAX_MEDIA_S)
        end = _number(row['end_s'],'end_s',0,MAX_MEDIA_S)
        if not .5 <= end-start <= 15:
            raise ValueError('mouth regions must be 0.5–15 seconds')
        width = _int(row['width'],'width',16,8192)
        height = _int(row['height'],'height',16,8192)
        if not isinstance(row['fps'],str) or not re.fullmatch(r'[1-9][0-9]{0,5}/[1-9][0-9]{0,5}',row['fps']):
            raise ValueError('fps must be an exact positive rational string')
        fps = Fraction(row['fps'])
        if not 10 <= fps <= 60:
            raise ValueError('mouth fps must be 10–60')
        roi = row['roi']
        if not isinstance(roi,list) or len(roi)!=4:
            raise ValueError('roi must be [x,y,w,h] native coded pixels')
        x,y,w,h = [_int(v,'roi',0,8192) for v in roi]
        if w<4 or h<4 or w*h>65536 or x+w>width or y+h>height:
            raise ValueError('roi must be in bounds with 16–65536 pixels')
        lag = _int(row.get('max_lag_frames',12),'max_lag_frames',1,12)
        if (end-start)*float(fps)<max(10,lag+6):
            raise ValueError('mouth region too short for requested lag')
        mouths.append({'id':id_, 'start_s':start, 'end_s':end, 'width':width,'height':height,
                       'fps':fps, 'roi':roi, 'luma_threshold':_int(row.get('luma_threshold',110),'luma_threshold',1,254),
                       'max_lag_frames':lag})
    return refs, mouths


def _run(binary, args, timeout=60, include_stderr=False):
    try:
        result = subprocess.run([str(binary),*args], stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, check=True, timeout=timeout)
        return (result.stdout,result.stderr) if include_stderr else result.stdout
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as exc:
        # Avoid leaking paths/raw media or uncontrolled stderr into JSON.
        raise TimelineError(f'local media tool failed: {type(exc).__name__}') from exc


def _probe(path, binary, max_duration):
    raw = _run(binary,['-v','error',*LOCAL_OPTIONS,'-show_entries',
                      'format=start_time,duration:stream=codec_type,sample_rate,channels,width,height,r_frame_rate,avg_frame_rate,time_base,start_time',
                      '-of','json',str(path)])
    try:
        d=json.loads(raw)
        duration=float(d['format']['duration'])
        origin=float(d['format'].get('start_time',0))
        if not math.isfinite(duration) or not 0<duration<=max_duration or not math.isfinite(origin):
            raise ValueError()
        return d, duration, origin
    except (ValueError,KeyError,TypeError) as exc:
        raise TimelineError('missing, unsupported, or excessive media duration/origin') from exc


def _stream(d, kind):
    streams = [s for s in d.get('streams',[]) if s.get('codec_type')==kind]
    if len(streams)>1 and kind=='audio':
        raise TimelineError('multiple audio streams; explicit source selection not implemented')
    if len(streams)>1 and kind=='video':
        raise TimelineError('multiple video streams; explicit source selection not implemented')
    return streams[0] if streams else None


def _frames(path, binary, kind, duration):
    # No seek for audio: preserve actual first decoded PTS; short bounded intervals
    # and timeout prevent accidental unbounded media scans.
    fields='best_effort_timestamp_time,nb_samples' if kind=='a' else 'best_effort_timestamp_time'
    raw=_run(binary,['-v','error',*LOCAL_OPTIONS,'-threads','2','-select_streams',kind+':0',
                     '-read_intervals',f'%+{duration+.1:.6f}','-show_frames',
                     '-show_entries','frame='+fields,'-of','json',str(path)],timeout=120)
    try:
        frames=json.loads(raw)['frames']
        if not isinstance(frames,list) or not frames:
            raise ValueError()
        return frames
    except (ValueError,KeyError,TypeError) as exc:
        raise TimelineError('no decoded timeline frames') from exc


def _continuous_audio(path, probe, duration, stream, ffmpeg, ffprobe):
    try:
        sr=int(stream['sample_rate']);channels=int(stream['channels'])
        native_tb=float(Fraction(stream['time_base']))
        if not 8000<=sr<=192000 or not 1<=channels<=8 or not 0<native_tb<=.002:
            raise ValueError()
        frames=_frames(path,ffprobe,'a',duration)
        pts=np.asarray([float(f['best_effort_timestamp_time']) for f in frames],np.float64)
        counts=np.asarray([int(f['nb_samples']) for f in frames],np.int64)
        if not np.all(np.isfinite(pts)) or np.any(counts<=0):
            raise ValueError()
        expected=counts[:-1]/sr
        absolute_expected=pts[0]+np.r_[0.,np.cumsum(counts[:-1],dtype=np.float64)/sr]
        tol=max(1.5*native_tb, 2/sr,2e-6)
        if np.any(np.diff(pts)<=0) or np.any(np.abs(np.diff(pts)-expected)>tol) or np.any(np.abs(pts-absolute_expected)>tol):
            raise TimelineError('audio decoded PTS contain gaps, overlap or discontinuity')
        total=int(counts.sum())
        if total/sr>duration+.1:
            raise TimelineError('audio frame duration exceeds probed bound')
    except (KeyError,ValueError,TypeError,ZeroDivisionError,OverflowError) as exc:
        raise TimelineError('audio frame PTS/sample count or stream unsupported') from exc
    data=_run(ffmpeg,['-v','error','-nostdin','-threads','2',*LOCAL_OPTIONS,'-i',str(path),'-map','0:a:0',
                     '-vn','-ac','1','-ar',str(ANALYSIS_SR),'-t',f'{duration+.1:.6f}',
                     '-f','f32le','-'])
    if len(data)%4:
        raise TimelineError('partial decoded audio sample')
    pcm=np.frombuffer(data,dtype='<f4')
    if abs(len(pcm)-total*ANALYSIS_SR/sr)>2 or not np.all(np.isfinite(pcm)):
        raise TimelineError('decoded samples do not match verified native sample timeline')
    return pcm,float(pts[0]),{'native_sample_rate_hz':sr,'native_channels':channels,
                              'native_samples':total,'first_pts_s':float(pts[0]),
                              'analysis_sample_rate_hz':ANALYSIS_SR,
                              'analysis_channels':1,'analysis_samples':len(pcm),
                              'pts_tolerance_s':tol}


def _sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):
            h.update(chunk)
    return h.hexdigest()


def _ncc(reference, mix, center, search):
    # Time-domain normalized Pearson correlation over each sample-local window,
    # demeaned reference and candidate; FFT numerator + float64 cumsums.
    r=np.asarray(reference,dtype=np.float64)
    y=np.asarray(mix,dtype=np.float64)
    r-=r.mean(); n=len(r)
    if n<ANALYSIS_SR//5 or len(y)<n or np.dot(r,r)<n*1e-10:
        return 'UNCERTAIN_LOW_CORRELATION',None,None,None
    size=1<<(len(y)+n-2).bit_length()
    convolution=np.fft.irfft(np.fft.rfft(y,size)*np.fft.rfft(r[::-1],size),size)
    numerator=convolution[n-1:len(y)]
    squares=np.r_[0.,np.cumsum(y*y)]
    sums=np.r_[0.,np.cumsum(y)]
    energy=np.maximum(0.,squares[n:]-squares[:-n]-(sums[n:]-sums[:-n])**2/n)
    denom=np.sqrt(energy*np.dot(r,r))
    scores=np.divide(numerator,denom,out=np.zeros_like(numerator),where=denom>n*1e-10)
    scores=np.clip(scores,-1.,1.)
    idx=int(np.argmax(scores)); best=float(scores[idx])
    exclusion=round(.020*ANALYSIS_SR)
    competitor=np.r_[scores[:max(0,idx-exclusion)],scores[min(len(scores),idx+exclusion+1):]]
    runner=float(np.max(competitor)) if len(competitor) else None
    if best<MIN_NCC:
        return 'UNCERTAIN_LOW_CORRELATION',None,best,runner
    if runner is not None and best-runner<MIN_PEAK_GAP:
        return 'UNCERTAIN_AMBIGUOUS_CORRELATION',None,best,runner
    if idx<=1 or idx>=len(scores)-2:
        return 'UNCERTAIN_SEARCH_BOUNDARY',None,best,runner
    return 'MATCHED',idx-center,best,runner


def _ref_result(row,status,**kw):
    return {'id':row['id'],'expected_start_s':row['start_s'],'search_s':row['search_s'],
            'reference_sha256':row['sha256'],'status':status,
            'offset_s':None,'ncc':None, 'runner_up_ncc':None, **kw}


def _do_ref(row, mix, audio_start, ffmpeg, ffprobe):
    p=row['path']
    if not p.exists():
        return _ref_result(row,'MISSING_REFERENCE')
    if not p.is_file() or p.stat().st_size>MAX_REF_BYTES:
        return _ref_result(row,'UNSUPPORTED_REFERENCE')
    if _sha(p)!=row['sha256']:
        return _ref_result(row,'REFERENCE_HASH_MISMATCH')
    try:
        d,dur,_=_probe(p,ffprobe,MAX_REF_S)
        stream=_stream(d,'audio')
        if stream is None:
            return _ref_result(row,'UNSUPPORTED_REFERENCE',detail='no audio stream')
        raw,_,info=_continuous_audio(p,d,dur,stream,ffmpeg,ffprobe)
        center=round((row['start_s']-audio_start)*ANALYSIS_SR)
        margin=round(row['search_s']*ANALYSIS_SR)
        a=center-margin;b=center+len(raw)+margin
        # A clipped search cannot prove the absence of a valid match outside the decoded interval.
        if a<0 or b>len(mix):
            return _ref_result(row,'UNSUPPORTED_TIMELINE',detail='full search window falls outside decoded audio')
        status,delta,best,second=_ncc(raw,mix[a:b],margin,margin)
        return _ref_result(row,status,reference=info,
                           offset_s=round(delta/ANALYSIS_SR,6) if delta is not None else None,
                           ncc=round(best,6) if best is not None else None,
                           runner_up_ncc=round(second,6) if second is not None else None)
    except TimelineError as exc:
        return _ref_result(row,'UNSUPPORTED_TIMELINE',detail=str(exc))


def _mouth_result(row,status,**kw):
    return {'id':row['id'],'start_s':row['start_s'],'end_s':row['end_s'],
            'roi_native_xywh':row['roi'],'status':status,'best_audio_lag_frames':None,
            'lag_s':None,'correlation':None,**kw}


def _video_pts(path,ffprobe,duration,stream):
    frames=_frames(path,ffprobe,'v',duration)
    try:
        pts=np.asarray([float(f['best_effort_timestamp_time']) for f in frames])
        if not np.all(np.isfinite(pts)) or np.any(np.diff(pts)<=0):
            raise ValueError()
        return pts
    except (ValueError,KeyError,TypeError) as exc:
        raise TimelineError('invalid decoded video PTS') from exc


def _do_mouth(path,row,mix,audio_start,origin,video,pts,ffmpeg):
    try:
        actual=(int(video['width']),int(video['height']))
        rate=Fraction(video['avg_frame_rate']);time_base=float(Fraction(video['time_base']))
    except (KeyError,TypeError,ValueError,ZeroDivisionError):
        return _mouth_result(row,'UNSUPPORTED_GEOMETRY',detail='missing coded dimensions/fps/timebase')
    if actual!=(row['width'],row['height']) or rate!=row['fps']:
        return _mouth_result(row,'UNSUPPORTED_GEOMETRY',detail='configured native dimensions/fps mismatch')
    fps=float(rate); dt=1/fps
    start=row['start_s'];end=row['end_s'];length=end-start
    tol=min(dt*.2,max(.55*time_base,2e-6))
    # VFR, gaps and frame timestamp drift inside this exact region are rejected,
    # not repaired by a forced output frame rate. Align explicit clip bounds
    # to actual source frame presentation timestamps.
    expected_count=round(length*fps)
    if abs(length-expected_count*dt)>tol:
        return _mouth_result(row,'UNSUPPORTED_TIMELINE',detail='range not on native frame boundaries')
    media_pts=pts-origin
    mask=(media_pts>=start-tol)&(media_pts<end-tol)
    selected=media_pts[mask]
    expected=start+np.arange(expected_count)*dt
    if len(selected)!=expected_count or np.max(np.abs(selected-expected),initial=0)>tol:
        return _mouth_result(row,'UNSUPPORTED_TIMELINE',detail='VFR/gap/range PTS mismatch')
    boundaries=np.rint((np.r_[selected,end]-audio_start)*ANALYSIS_SR).astype(np.int64)
    if boundaries[0]<0 or boundaries[-1]>len(mix) or np.any(np.diff(boundaries)<=0):
        return _mouth_result(row,'UNSUPPORTED_TIMELINE',detail='region not covered by continuous audio')
    x,y,w,h=row['roi']
    data,log=_run(ffmpeg,['-v','info','-nostdin','-threads','2','-filter_threads','2',*LOCAL_OPTIONS,
                     '-noautorotate','-copyts','-ss',f'{start:.9f}','-i',str(path),'-map','0:v:0','-an',
                     '-frames:v',str(expected_count),'-vf',f'format=gray,crop={w}:{h}:{x}:{y}:exact=1,showinfo',
                     '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-'],timeout=120,include_stderr=True)
    # Check presentation timestamps of the exact frames passed through the
    # ROI filter, not just their count. FFmpeg retains absolute source PTS.
    observed=re.findall(rb'showinfo[^\n]*? n:\s*(\d+) pts:\s*(-?\d+) pts_time:\s*([-+0-9.eE]+)',log)
    try:
        frame_ids=[int(i) for i,_,_ in observed]
        decoded_pts=np.array([float(t) for _,_,t in observed])
        if frame_ids!=list(range(expected_count)) or np.max(np.abs(decoded_pts-(selected+origin)),initial=0)>max(tol,2e-6):
            return _mouth_result(row,'UNSUPPORTED_TIMELINE',detail='ROI filter frame PTS mismatch')
    except (ValueError,TypeError):
        return _mouth_result(row,'UNSUPPORTED_TIMELINE',detail='invalid ROI filter frame PTS')
    if len(data)!=expected_count*w*h:
        return _mouth_result(row,'UNSUPPORTED_TIMELINE',detail='decoded ROI frame count does not match native PTS')
    frames=np.frombuffer(data,dtype=np.uint8).reshape((expected_count,h,w))
    dark=(frames<row['luma_threshold']).sum(axis=(1,2)).astype(np.float64)
    rms=np.array([np.sqrt(np.mean(np.square(mix[a:b],dtype=np.float64))) for a,b in zip(boundaries,boundaries[1:])])
    if np.std(dark)<1e-6 or np.std(rms)<1e-7:
        return _mouth_result(row,'UNDEFINED_STATIC_OR_SILENT',frames=expected_count)
    scores=[]
    for lag in range(-row['max_lag_frames'],row['max_lag_frames']+1):
        xx=rms[max(lag,0):min(len(rms)+lag,len(rms))]
        yy=dark[max(-lag,0):min(len(dark)-lag,len(dark))]
        if len(xx)<6 or np.std(xx)<1e-7 or np.std(yy)<1e-6:
            continue
        scores.append({'audio_lag_frames':lag,'correlation':round(float(np.corrcoef(xx,yy)[0,1]),6)})
    scores.sort(key=lambda v:v['correlation'],reverse=True)
    if not scores:
        return _mouth_result(row,'UNDEFINED_STATIC_OR_SILENT',frames=expected_count)
    best=scores[0]
    # A maximum correlation can be spurious for varied camera/face/background.
    # Do not return an offset verdict for weak evidence; still show candidate scores.
    if not _clear_mouth_peak(scores,row['max_lag_frames']):
        return _mouth_result(row,'UNCERTAIN_COARSE_ONLY',frames=expected_count,top_lags=scores[:3])
    return _mouth_result(row,'MEASURED_COARSE_ONLY',frames=expected_count,top_lags=scores[:3],
                         best_audio_lag_frames=best['audio_lag_frames'],
                         lag_s=round(best['audio_lag_frames']/fps,6),correlation=best['correlation'],
                         fps=str(rate),luma_threshold=row['luma_threshold'])


def _clear_mouth_peak(scores,max_lag_frames):
    """Conservative coarse activity proxy; adjacent near-ties are uncertain."""
    if not scores:
        return False
    best=scores[0]
    return (best['correlation']>=.5 and abs(best['audio_lag_frames'])!=max_lag_frames
            and (len(scores)==1 or best['correlation']-scores[1]['correlation']>=.03))


def analyze_audio(path,config,*,ffmpeg='ffmpeg',ffprobe='ffprobe'):
    """Return bounded JSON-compatible audio placement/ROI diagnostics.

    Invalid config/path raises ValueError; unsupported media produce explicit status.
    Positive reference offset means actual audio occurs later than expected.
    No output files/network calls. This does not evaluate audible performance.
    """
    p=_filename(path).resolve()
    if not p.is_file() or p.stat().st_size>MAX_MEDIA_BYTES:
        raise ValueError('input must be a bounded local regular file')
    refs,mouths=_validate(config,p.parent)
    result={'schema_version':1,'analysis_version':'audio-regions-1.0','source_sha256':_sha(p),'evidence_kind':'DETERMINISTIC_AUDIO_AND_COARSE_AV_MEASUREMENT',
            'native_audio_perception':False,'limitations':MEASUREMENT_LIMIT,
            'references':[],'mouth_regions':[]}
    def skip(status,detail=None):
        result.update(audio_status=status,detail=detail)
        result['references']=[_ref_result(r,status,detail=detail) for r in refs]
        result['mouth_regions']=[_mouth_result(r,status,detail=detail) for r in mouths]
        return result
    if np is None:
        return skip('UNAVAILABLE_NUMPY')
    try:
        d,duration,origin=_probe(p,ffprobe,MAX_MEDIA_S)
        audio=_stream(d,'audio')
        if audio is None:
            return skip('NO_AUDIO')
        mix,first,info=_continuous_audio(p,d,duration,audio,ffmpeg,ffprobe)
        audio_start=first-origin
        result.update(audio_status='MEASURED',audio=info,media_origin_pts_s=origin)
    except TimelineError as exc:
        return skip('UNSUPPORTED_TIMELINE',str(exc))
    result['references']=[_do_ref(r,mix,audio_start,ffmpeg,ffprobe) for r in refs]
    if mouths:
        try:
            video=_stream(d,'video')
            if video is None:
                result['mouth_regions']=[_mouth_result(r,'NO_VIDEO') for r in mouths]
            else:
                pts=_video_pts(p,ffprobe,duration,video)
                for r in mouths:
                    try:
                        result['mouth_regions'].append(_do_mouth(p,r,mix,audio_start,origin,video,pts,ffmpeg))
                    except TimelineError as exc:
                        result['mouth_regions'].append(_mouth_result(r,'UNSUPPORTED_TIMELINE',detail=str(exc)))
        except TimelineError as exc:
            result['mouth_regions']=[_mouth_result(r,'UNSUPPORTED_TIMELINE',detail=str(exc)) for r in mouths]
    return result
