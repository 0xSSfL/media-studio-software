"""Original procedural Foley and quiet ambience, no music or reference audio."""
import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io.wavfile import write
R=48000; T=15; N=R*T
rng=np.random.default_rng(1274)
x=np.zeros((N,2),dtype=np.float32)
def add(t,s,pan=0,amp=1):
    i=int(t*R);s=s[:N-i]*amp; n=len(s)
    x[i:i+n,0]+=s*np.sqrt((1-pan)/2); x[i:i+n,1]+=s*np.sqrt((1+pan)/2)
def noise(d,lo,hi):
    a=rng.normal(0,1,int(R*d));return sosfilt(butter(3,[lo,hi],fs=R,btype='bandpass',output='sos'),a)
def env(d,attack=.008,decay=.075):
    a=np.arange(int(R*d))/R;return np.minimum(a/attack,1)*np.exp(-a/decay)
def thump(t,pan,amp=1):
    d=.19;q=np.arange(int(R*d))/R
    s=(.65*np.sin(2*np.pi*(99*q-69*q*q))*np.exp(-q*33)+.7*noise(d,90,2700)*np.exp(-q*20))*np.minimum(q/.006,1)
    add(t,s,pan,.34*amp)
# Quiet Tangier courtyard breeze/room, birds and intermittent cloth movement.
a=noise(T,80,630); b=noise(T,190,3500)
x[:,0]+=.020*a+.006*b; x[:,1]+=.017*a+.010*noise(T,130,1700)
for t,pan in [(0.5,-.5),(1.26,.7),(13.35,-.55)]:
    d=.23;q=np.arange(int(R*d))/R
    add(t,np.sin(2*np.pi*(2150*q+950*q*q+55*np.sin(q*15)))*env(d,.015,.10),pan,.018)
# Gait contact clock actual animation: 5 distinct steps, quieter initial distance.
for i,t in enumerate([2.57,3.01,3.43,3.88,4.34,4.79]):thump(t,-.82+.09*i,.45+.07*i)
for t in (3.08,3.96,4.65,6.10):add(t,noise(.26,500,7200)*env(.26,.025,.14),-.28,.045)
# Two impatient fingertip taps on the tabletop, opening hook.
for t in (.38,.82):add(t,noise(.085,550,3400)*env(.085,.002,.02),.35,.19)
# Box on wood, fingers, tiny hinged creak.
thump(6.20,-.08,.73)
add(6.24,noise(.14,600,3400)*env(.14,.002,.035),-.04,.11)
q=np.arange(int(R*.52))/R
add(7.48,np.sin(2*np.pi*(450*q+170*q*q))*noise(.52,700,4300)*env(.52,.065,.24),-.02,.16)
add(7.95,noise(.13,120,2800)*env(.13,.003,.043),-.03,.28)
# Paper flutter, rustle and soft airy rise. Not a melody or reconstruction.
for i in range(6):
    t=8.04+i*.14;d=.65;q=np.arange(int(R*d))/R
    a=noise(d,1000,6100)*(.4+.6*np.sin(2*np.pi*13*q)**2)*env(d,.025,.30)
    add(t,a,(-2.5+i)*.22,.10)
# Recoil and sleeve, landing butterfly on palm.
for t,pan,amp in [(8.81,.42,.45),(9.27,.60,.34),(11.18,.52,.25),(11.52,.35,.25)]:thump(t,pan,amp)
add(8.96,noise(.31,300,2500)*env(.31,.03,.12),.52,.085)
add(9.19,noise(.25,400,3800)*env(.25,.02,.10),.76,.064)
add(12.4,noise(.18,900,5200)*env(.18,.006,.07),.31,.06)
# A final tiny paper tap on mother's scarf, then breath of quiet for comic reaction.
add(13.55,noise(.11,1200,5200)*env(.11,.003,.04),.72,.08)
# Gentle courtyard tail; fade without abrupt cut.
x*=np.minimum(np.arange(N)/(.1*R),1)[:,None]
x*=np.minimum((N-np.arange(N))/(.3*R),1)[:,None]
peak=np.max(np.abs(x)); x*=.60/max(peak,.20)
write('original-foley.wav',R,np.int16(x*32767))
print('Original 15s stereo Foley, peak',float(np.max(np.abs(x))))
