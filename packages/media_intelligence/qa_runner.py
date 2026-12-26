"""Reusable Technical-QA runner.

Usage: qa_runner.py <video.mp4> [--baseline <video.mp4>] [--cuts 0,4.05,...]
Outputs JSON: hash, probe, decode/black/freeze/silence scans, loudnorm,
frame-diff + duplicate-frame + phase-correlation shift metrics per segment.
Metrics are diagnostics, not quality scores.
"""
import argparse, hashlib, json, math, os, subprocess, sys
from pathlib import Path
try:
    import numpy as np
except ImportError:  # stdlib core (probe/scans/loudnorm) runs without numpy
    np = None
FFMPEG = os.environ.get('QA_FFMPEG', 'ffmpeg')
FFPROBE = os.environ.get('QA_FFPROBE', 'ffprobe')

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
    return h.hexdigest()

def probe(path, *, count_frames=True, local_only=False):
    cmd = [FFPROBE, '-v', 'error']
    if local_only:
        cmd += ['-protocol_whitelist', 'file,pipe', '-format_whitelist',
                'mov,mp4,m4a,3gp,3g2,mj2,mp3,wav,matroska,webm,ogg,flac,aac,avi,mpegts']
    if count_frames:
        cmd.append('-count_frames')
    cmd += ['-show_streams', '-show_format', '-of', 'json', path]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=45) if local_only else run(cmd)
    if local_only and r.returncode != 0:
        raise ValueError('local media probe failed or container not supported')
    d = json.loads(r.stdout)
    out = {'duration': float(d['format']['duration']), 'size': int(d['format']['size'])}
    for s in d['streams']:
        if s['codec_type'] == 'video':
            out['video'] = {k: s.get(k) for k in
                            ('codec_name', 'width', 'height', 'r_frame_rate',
                             'nb_read_frames', 'duration')}
        if s['codec_type'] == 'audio':
            out['audio'] = {k: s.get(k) for k in
                            ('codec_name', 'sample_rate', 'channels', 'duration')}
    return out

def scan(path, vf, label):
    r = run([FFMPEG, '-v', 'info', '-i', path, '-vf', vf, '-f', 'null', '-'])
    hits = [ln.strip() for ln in r.stderr.splitlines()
            if label in ln.lower() and ('start' in ln or 'end' in ln
                                        or label == 'error')]
    return hits[:20]

def loudnorm(path):
    r = run([FFMPEG, '-v', 'info', '-i', path, '-af',
             'loudnorm=I=-16:TP=-1.5:print_format=json', '-f', 'null', '-'])
    tail = r.stderr[r.stderr.rfind('{'):]
    try:
        d = json.loads(tail[:tail.rfind('}')+1])
        return {'input_i': float(d['input_i']), 'input_tp': float(d['input_tp'])}
    except Exception:
        return {'error': 'loudnorm parse failed'}

def motion(path, cuts, fps=30):
    if np is None:
        return {'error': 'numpy not installed; motion metrics skipped (see requirements.lock.txt)'}
    W, H = 480, 270
    p = subprocess.Popen([FFMPEG, '-v', 'error', '-i', path, '-vf',
                          f'scale={W}:{H},format=gray', '-f', 'rawvideo', '-'],
                         stdout=subprocess.PIPE)
    frames = []
    while True:
        buf = p.stdout.read(W*H)
        if len(buf) < W*H: break
        frames.append(np.frombuffer(buf, np.uint8).reshape(H, W).astype(np.float32))
    p.wait()
    if len(frames) < 2:
        return {'frames': len(frames), 'error': 'fewer than 2 frames decoded'}
    F = np.stack(frames); diff = np.abs(np.diff(F, axis=0)).mean(axis=(1, 2))
    win = np.outer(np.hanning(H), np.hanning(W)).astype(np.float32)
    shifts, prev = [], np.fft.rfft2((F[0]-F[0].mean())*win)
    for i in range(1, len(F)):
        cur = np.fft.rfft2((F[i]-F[i].mean())*win)
        R = prev*np.conj(cur); R /= (np.abs(R)+1e-9)
        c = np.fft.irfft2(R, s=(H, W))
        y, x = np.unravel_index(np.argmax(c), c.shape)
        shifts.append((float(x-W if x > W//2 else x), float(y-H if y > H//2 else y)))
        prev = cur
    S = np.array(shifts)
    segs = []
    bounds = cuts + [len(F)/fps]
    for a, b in zip(bounds[:-1], bounds[1:]):
        i0, i1 = int(a*fps), min(int(b*fps), len(diff))
        d, s = diff[i0:i1], S[i0:i1]
        if len(d) == 0:
            segs.append({'t': [a, round(b, 2)], 'error': 'empty segment'}); continue
        segs.append({'t': [a, round(b, 2)], 'diff_median': round(float(np.median(d)), 3),
                     'diff_p95': round(float(np.percentile(d, 95)), 3),
                     'diff_max': round(float(d.max()), 2),
                     'dup_lt0p05': int((d < 0.05).sum()),
                     'shift_mag_p95_px480': round(float(np.percentile(
                         np.hypot(s[:, 0], s[:, 1]), 95)), 2)})
    return {'frames': len(F), 'dup_lt0p05_total': int((diff < 0.05).sum()),
            'dup_times': [round(float((i+1)/fps), 2)
                          for i in np.where(diff < 0.05)[0]],
            'top_transitions': [{'t': round(float((i+1)/fps), 3),
                                 'diff': round(float(diff[i]), 2)}
                                for i in np.argsort(-diff)[:8]],
            'segments': segs}

def _read_region_config(ap, path, label):
    """Read bounded JSON syntax before media access; modules validate region schemas."""
    if path is None:
        return None
    def no_duplicates(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError(f"duplicated config key: {key}")
            out[key] = value
        return out
    try:
        src = Path(path)
        if not src.is_file() or src.stat().st_size > 1_000_000:
            raise ValueError("expected a local regular JSON file, at most 1 MB")
        def reject_constant(value):
            raise ValueError(f"non-finite config number: {value}")
        conf = json.loads(src.read_text(encoding="utf-8"),
                          object_pairs_hook=no_duplicates, parse_constant=reject_constant)
        if not isinstance(conf, dict):
            raise ValueError("expected JSON object")
        return conf
    except (ValueError, OSError, UnicodeError) as e:
        ap.error(f"{label} config: {e}")

def _json_safe(value):
    # Legacy loudnorm can yield -inf for silence; strict regional evidence JSON
    # expresses undefined measurements as null, not an invalid JSON number.
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    return value

def main(argv=None):
    ap = argparse.ArgumentParser(description='Technical QA: probe/black/freeze/loudnorm/motion as JSON.')
    ap.add_argument('video'); ap.add_argument('--baseline')
    ap.add_argument('--cuts', default='0', help='comma-separated segment start seconds')
    ap.add_argument('--fps', type=float, default=30, help='assumed fps for existing global motion segments (default 30)')
    ap.add_argument('--temporal-regions', help='opt-in JSON local temporal region diagnostics (not artistic verdict)')
    ap.add_argument('--audio-regions', help='opt-in JSON audio reference/timing diagnostics (not listening)')
    ap.add_argument('--regions-only', action='store_true',
                    help='explicitly skip legacy global scans and run requested regional diagnostics only')
    a = ap.parse_args(argv)
    if a.regions_only and not (a.temporal_regions or a.audio_regions):
        ap.error('--regions-only requires --temporal-regions and/or --audio-regions')
    if a.regions_only and a.baseline:
        ap.error('--regions-only does not support --baseline (run each clip separately)')
    temporal_config = _read_region_config(ap, a.temporal_regions, 'temporal')
    audio_config = _read_region_config(ap, a.audio_regions, 'audio')
    regional = temporal_config is not None or audio_config is not None
    if regional and not a.regions_only:
        ap.error('regional diagnostics requires --regions-only; run legacy global QA separately')
    # Existing behavior and output structure are unchanged unless opt-in flags are present.
    if regional:
        if not Path(a.video).is_file():
            ap.error('regional diagnostics require a local regular video file')
        a.video = str(Path(a.video).resolve())
        if Path(a.video).stat().st_size > 2 * 1024**3:
            ap.error('regional input exceeds 2 GiB; use a local scene clip')
        if a.baseline and not Path(a.baseline).is_file():
            ap.error('regional diagnostics require a local regular baseline file')
    cuts = [float(x) for x in a.cuts.split(',')]
    try:
        rep = {'artefact': a.video, 'sha256': sha256(a.video), 'probe': probe(a.video, count_frames=not a.regions_only, local_only=regional)}
    except (ValueError, OSError, KeyError, TypeError, subprocess.TimeoutExpired) as e:
        if regional:
            ap.error(f'regional input probe could not establish duration and size: {e}')
        raise
    if not a.regions_only:
        rep.update({'decode_errors': scan(a.video, 'null', 'error'),
                    'black': scan(a.video, 'blackdetect=d=0.5:pix_th=0.05', 'black_'),
                    'freeze': scan(a.video, 'freezedetect=n=-60dB:d=0.5', 'freeze_'),
                    'loudnorm': loudnorm(a.video), 'motion': motion(a.video, cuts, a.fps)})
    if a.baseline:
        rep['baseline'] = {'artefact': a.baseline, 'sha256': sha256(a.baseline),
                           'motion': motion(a.baseline, cuts, a.fps)}
    failed = False
    if regional:
        rep['review_scope'] = 'regional_diagnostics_only'
        rep['review_limitations'] = [
            'Measurements and candidate alerts are not proof of natural motion, acting, semantic video perception or native-language listening.',
            'Independently review the actual complete scene and audio; report unavailable modalities explicitly.',
            'Null non-finite measure denotes unavailable/undefined, not a zero score.',
            'Temporal windows/cuts use actual absolute video PTS; audio windows use media-origin-relative seconds. Normalize explicitly for nonzero origins before comparing.',
            'ROIs are native coded coordinates, not rotated display coordinates; normalize rotated media first.'
        ]
    if temporal_config is not None:
        try:
            from temporal_regions import analyze_video
            rep['temporal_regions'] = analyze_video(a.video, temporal_config, ffmpeg=FFMPEG, ffprobe=FFPROBE)
        except (ValueError, OSError, ImportError) as e:
            rep['temporal_regions'] = {'status':'error','detail':str(e)}
        failed |= rep['temporal_regions'].get('status') != 'complete'
    if audio_config is not None:
        try:
            from audio_regions import analyze_audio
            rep['audio_regions'] = analyze_audio(a.video, audio_config, ffmpeg=FFMPEG, ffprobe=FFPROBE)
        except (ValueError, OSError, ImportError) as e:
            rep['audio_regions'] = {'status':'error','detail':str(e)}
        failed |= rep['audio_regions'].get('status') == 'error' or rep['audio_regions'].get('audio_status') != 'MEASURED'
    print(json.dumps(_json_safe(rep), indent=1, allow_nan=False) if regional else json.dumps(rep, indent=1))
    return 2 if failed else 0

if __name__ == '__main__':
    sys.exit(main())
