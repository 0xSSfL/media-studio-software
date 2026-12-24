"""Reusable Technical-QA runner.

Usage: qa_runner.py <video.mp4> [--baseline <video.mp4>] [--cuts 0,4.05,...]
Outputs JSON: hash, probe, decode/black/freeze/silence scans, loudnorm,
frame-diff + duplicate-frame + phase-correlation shift metrics per segment.
Metrics are diagnostics, not quality scores.
"""
import argparse, hashlib, json, os, subprocess, sys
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

def probe(path):
    r = run([FFPROBE, '-v', 'error', '-count_frames', '-show_streams',
             '-show_format', '-of', 'json', path])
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

def main(argv=None):
    ap = argparse.ArgumentParser(description='Technical QA: probe/black/freeze/loudnorm/motion as JSON.')
    ap.add_argument('video'); ap.add_argument('--baseline')
    ap.add_argument('--cuts', default='0', help='comma-separated segment start seconds')
    ap.add_argument('--fps', type=float, default=30, help='assumed fps for motion segments (default 30)')
    a = ap.parse_args(argv)
    cuts = [float(x) for x in a.cuts.split(',')]
    rep = {'artefact': a.video, 'sha256': sha256(a.video), 'probe': probe(a.video),
           'decode_errors': scan(a.video, 'null', 'error'),
           'black': scan(a.video, 'blackdetect=d=0.5:pix_th=0.05', 'black_'),
           'freeze': scan(a.video, 'freezedetect=n=-60dB:d=0.5', 'freeze_'),
           'loudnorm': loudnorm(a.video), 'motion': motion(a.video, cuts, a.fps)}
    if a.baseline:
        rep['baseline'] = {'artefact': a.baseline, 'sha256': sha256(a.baseline),
                           'motion': motion(a.baseline, cuts, a.fps)}
    print(json.dumps(rep, indent=1))
    return 0

if __name__ == '__main__':
    sys.exit(main())
