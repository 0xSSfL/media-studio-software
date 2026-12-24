"""Synthesised ambience/SFX/music only (own generation, rights-clean).
No samples, no library audio. 48kHz float arrays."""
import numpy as np
SR = 48000
rng = np.random.default_rng(7)

def _env(n, a=0.005, d=None):
    e = np.ones(n); ai = min(n, int(a*SR))
    e[:ai] = np.linspace(0, 1, ai)
    if d:
        di = min(n, int(d*SR)); e[-di:] *= np.linspace(1, 0, di)
    return e

def tone(freq, dur, amp=0.3, decay=None, slide=0.0):
    t = np.arange(int(dur*SR)) / SR
    f = freq * (1 + slide * t / max(dur, 1e-6))
    ph = 2*np.pi*np.cumsum(f)/SR
    y = np.sin(ph) * amp * _env(len(t), d=decay or dur*0.8)
    return y

def noise(dur, amp=0.2, lp=0.1):
    n = int(dur*SR); x = rng.standard_normal(n)
    y = np.zeros(n); a = lp
    for i in range(1, n):
        y[i] = y[i-1] + a*(x[i]-y[i-1])
    return y / (np.abs(y).max()+1e-9) * amp * _env(n, 0.01, dur*0.5)

def mix_into(buf, sig, at, gain=1.0):
    i = int(at*SR); j = min(len(buf), i+len(sig))
    if j > i:
        buf[i:j] += sig[:j-i] * gain

def ambience(dur):
    """Morning street: soft filtered noise bed + sparse bird chirps."""
    n = int(dur*SR); bed = noise(dur, 0.05, 0.02) + noise(dur, 0.02, 0.2)
    bed = bed[:n] if len(bed) >= n else np.pad(bed, (0, n-len(bed)))
    t = 1.5
    while t < dur - 1:
        f = rng.uniform(2400, 4200)
        chirp = tone(f, 0.12, 0.035, slide=rng.uniform(-0.25, 0.3))
        mix_into(bed, chirp, t); mix_into(bed, chirp*0.7, t+0.18)
        t += rng.uniform(2.5, 6.0)
    return bed

def sfx(name):
    if name == "jingle":      # keys in cap: metallic partials
        y = np.zeros(int(0.5*SR))
        for f in (5200, 6800, 8300, 10400):
            mix_into(y, tone(f, 0.35, 0.10), rng.uniform(0, 0.08))
            mix_into(y, tone(f*1.01, 0.3, 0.07), rng.uniform(0.12, 0.2))
        return y
    if name == "door_click":
        y=np.zeros(int(0.15*SR)); mix_into(y, noise(0.06,0.5,0.7),0); mix_into(y, tone(180,0.12,0.25),0); return y
    if name == "key_scrape":
        y = noise(0.35, 0.16, 0.85); return y * np.linspace(0.4, 1, len(y))
    if name == "key_turn_fail":
        y = np.zeros(int(0.6*SR)); mix_into(y, sfx("key_scrape"), 0)
        mix_into(y, noise(0.08, 0.3, 0.6), 0.4); return y
    if name == "phone_muffled":
        y = np.zeros(int(1.6*SR))
        for i in range(4):
            mix_into(y, tone(880, 0.18, 0.05), i*0.4)
            mix_into(y, tone(1174, 0.18, 0.04), i*0.4+0.2)
        return y * 0.8
    if name == "phone_buzz":
        y = np.zeros(int(0.7*SR))
        for i in range(3):
            mix_into(y, tone(160, 0.15, 0.12), i*0.25)
        return y
    if name == "tea_clink":
        y=np.zeros(int(0.3*SR)); mix_into(y,tone(3400,0.25,0.12),0); mix_into(y,tone(5100,0.18,0.06),0); return y
    if name == "drawer_thud":
        y=np.zeros(int(0.3*SR)); mix_into(y,tone(95,0.25,0.4),0); mix_into(y,noise(0.1,0.2,0.15),0); return y
    if name == "keys_rattle":
        y = np.zeros(int(0.8*SR))
        for _ in range(14):
            mix_into(y, tone(rng.uniform(4000, 9000), 0.08, 0.05), rng.uniform(0, 0.6))
        return y
    if name == "broom_fall":
        y = np.zeros(int(0.9*SR)); mix_into(y, noise(0.4, 0.25, 0.3), 0)
        mix_into(y, tone(140, 0.3, 0.3), 0.35); mix_into(y, noise(0.2, 0.2, 0.5), 0.4)
        return y
    if name == "mail_slide":
        return noise(0.5, 0.14, 0.5)
    if name == "pigeon":
        y = np.zeros(int(0.8*SR))
        for i in range(3):
            mix_into(y, tone(520, 0.14, 0.07, slide=-0.15), i*0.22)
        mix_into(y, noise(0.25, 0.10, 0.6), 0.55); return y
    if name == "chair_scrape":
        return noise(0.35, 0.13, 0.35)
    if name == "cat_meow":
        y=np.zeros(int(0.5*SR)); mix_into(y,tone(720,0.45,0.10,slide=0.35),0); mix_into(y,tone(1440,0.4,0.03,slide=0.3),0); return y
    if name == "sticker":
        return noise(0.18, 0.12, 0.8)
    if name == "step":
        return noise(0.07, 0.10, 0.12)
    if name == "pop":
        return tone(420, 0.12, 0.15, slide=0.8)
    return np.zeros(int(0.1*SR))

def montage_music(dur):
    """Own plucked pattern (hijaz-flavoured), synth only."""
    scale = [293.66, 311.13, 370.0, 392.0, 440.0, 466.16, 554.37, 587.33]
    pat = [0, 2, 3, 2, 4, 3, 2, 1, 0, 2, 3, 5, 4, 3, 2, 1]
    y = np.zeros(int(dur*SR)); step = 0.24; t = 0.0; i = 0
    while t < dur - 0.3:
        f = scale[pat[i % len(pat)]]
        pluck = np.zeros(int(0.55*SR)); mix_into(pluck, tone(f,0.5,0.16),0); mix_into(pluck, tone(f*2,0.25,0.05),0); mix_into(pluck, tone(f*3.01,0.12,0.02),0)
        mix_into(y, pluck, t)
        if i % 4 == 0:
            mix_into(y, tone(146.83, 0.9, 0.10), t)
        t += step; i += 1
    fade = min(len(y), int(0.8*SR)); y[-fade:] *= np.linspace(1, 0, fade)
    return y
