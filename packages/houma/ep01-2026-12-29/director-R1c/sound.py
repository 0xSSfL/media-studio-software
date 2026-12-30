"""Preserve the original Darija takes. Native stereo 48 kHz with in-context Foley."""
import numpy as np, subprocess as sp,json
from scipy.signal import butter,sosfilt
from scipy.io import wavfile
sr=48000
rng=np.random.default_rng(49)
def at(t):return round(t*sr)
def gain(db):return 10**(db/20)
def ramp(n):return np.sin(np.linspace(0,np.pi/2,n))**2
def band(x,f,g):return sosfilt(butter(2,[f,g],btype='bandpass',fs=sr,output='sos'),x,axis=0)
def fit(v,db):return v*(gain(db)/max(1e-9,np.sqrt((v*v).mean())))
def blend(a,v,r,amount=1):
 b=a[:len(v)];q=np.ones(len(b))*amount;q[:r]*=ramp(r);q[-r:]*=ramp(r)[::-1];b+=q[:,None]*(v[:len(b)]-b)
def add(t,v,pan=0):
 start=at(t);track[start:start+len(v)]+=v[:,None]*np.sqrt([1-pan,1+pan])
def noise(t,d,db,f,g,pan=0,rate=3):
 x=np.arange(at(d))/at(d)
 v=band(rng.normal(size=len(x)),f,g)
 v*=np.sin(np.pi*x)**1.25*(.76+.24*np.cos(2*np.pi*rate*x))
 add(t,fit(v,db),pan)
def tap(t,notes,db,d=.19,pan=0):
 x=np.arange(at(d))/sr
 v=sum(np.sin(2*np.pi*x*a)/(i+1)**.7 for i,a in enumerate(notes))
 v=v*np.exp(-6*x/d)*np.minimum(1,x*1200)
 add(t,fit(v,db),pan)
def cloth(t,d,db):
 db-=5
 noise(t,d,db,165,940,-.13,1.1);noise(t+.02,d*.72,db-6,900,3420,.12,2.8)
def replace(a,b,src):
 l=at(b)-at(a);piece=track[at(29.58):at(30.78)];v=np.vstack([piece,piece[::-1]])[:l].copy()
 blend(track[at(a):],v,at(.045))
def tone(n):
 # Neutralize boxy low mids and recover presence from the exact dry speaker only.
 cues=json.load(open('src/%s/output/S0%s-timeline.json'%(n,n)))['cues']
 dry=wavfile.read('src/%s/output/S0%s-dry.wav'%(n,n))[1].astype(float)/32768
 for c in cues:
  if c['speaker']!='سي الطاهر':continue
  a,b=c['start_f']*2000,c['end_f']*2000
  src=dry[a:b];dst=track[a:b]
  k=(dst*src).sum()/max(.0001,(src**2).sum())
  print('dry fit',c['id'],round(k,3),round(np.corrcoef(dst[:,0],src[:,0])[0,1],3))
  if k<.07:continue
  from scipy.signal import sosfiltfilt
  def eq(f,g):return sosfiltfilt(butter(2,[f,g],btype='bandpass',fs=sr,output='sos'),src,axis=0)
  v=k*(.038*src-.20*eq(240,610)+.30*eq(1950,5200))
  blend(dst,dst+v,720)
def read(n,size):
 a=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i','in/%d.mp4'%n,'-vn','-ar','48000','-ac','2','-f','f32le','-']),dtype=np.float32).reshape(-1,2)
 assert abs(len(a)-size)<2048
 return np.pad(a[:size],((0,max(0,size-len(a))),(0,0)))
clips=[];lengths=[2280,2098,728,2005,1237,1410]
for i,size in enumerate(lengths,1):
 track=read(i,size*2000)
 if i==1:
  # Leave the alarm audible while attenuating the original high, flat hiss.
  a,b=at(1.74),at(2.71)
  v=track[a:b].copy()
  blend(track[a:b],track[a-at(.95):b-at(.95)].copy(),960)
  for a,b,src in [(4.32,5.92,13.7),(6.0,8.29,13.82),(11.36,12.23,13.6),(18.56,19.17,14),(20.93,21.55,14.5),(33.07,33.63,30)]:
   replace(a,b,src)
  for t,d,db in [(2,.39,-41),(4.48,.56,-39),(5.26,.32,-41),(6.12,.91,-37),(7.06,.58,-38),(7.52,.56,-41),(11.42,.31,-41),(18.69,.29,-40),(21.1,.33,-39),(33.17,.31,-40)]:
   cloth(t,d,db)
  tap(6.52,[98,179,271],-42,.42);tap(7.98,[87,145],-39,.38)
  for t in (32.2,32.84,35.48,35.81,36.15,36.5,36.85,37.18,37.56,37.9,38.25):tap(t,[153,292,412],-43,.126)
  tap(11.48,[379,988],-38,.12);tap(65.26,[1214,2195,2874],-35,.33);tap(65.28,[228,411],-38,.13)
 if i==2:tone(2)
 if i==3:
  track[:at(4.25)]*=np.linspace(.43,.87,at(4.25))[:,None]
  noise(.09,.76,-40,300,1750,.08,1.3);tap(.8,[66,118,334],-36,.51)
  noise(1.31,.56,-37,180,1410,-.14,1.1)
  for j,f in enumerate([66,79,90,101]):
   tap(f/24,[121+j*6,231,362,809],-40-j*.8,.16,.18-.12*j)
   noise(f/24-.019,.088,-41,800,3900)
  cloth(4.27,.38,-37)
 if i==4:
  for f in (895,1383):
   noise(f/24-.105,.122,-35,1100,4430,.21,2.1);tap(f/24,[330,580],-38,.06,.18)
  tap(1760/24,[109,196],-38,.28)
 if i==5:
  cloth(15.45,.28,-41)
  for f in [394,396,399]:noise(f/24,.065,-39,750,3800,-.16)
  tap(1107/24,[621,922,1314],-34,.09,-.21)
  tap(1131/24,[996,1602],-37,.1,-.21)
  # Lift out the repeated identification and affirmative. Both sides checked in speech gaps.
  wild5=track.copy();a,b=459*2000,577*2000
  track=np.concatenate((track[:a],track[b:]))
  blend(track[a-2200:],track[at(18.65):at(18.65)+4300].copy(),900)
 if i==6:
  tone(6)
  tap(942/24,[126,190,322],-34,.26,.4);cloth(41.67,.32,-40)
 clips.append(track)
# Continuous clean wild tracks from this very episode, equal-power overlap across every splice.
for i,(scene,start,db) in enumerate([(1,14,-41),(5,18.52,-40),(5,18.48,-41),(5,18.49,-40),(5,18.51,-41)]):
 a,b=clips[i:i+2];n=at(.43)
 wild=fit((wild5 if scene==5 else clips[scene-1])[at(start):at(start)+n*2].copy(),db)
 q=np.sin(np.linspace(0,np.pi,2*n))**2
 v=wild*q[:,None]
 a[-n:]+=v[:n];b[:n]+=v[n:]
for n,x in enumerate(clips,1):
 x=np.sign(x)*np.where(abs(x)<.79,abs(x),.79+.14*np.tanh((abs(x)-.79)/.14))
 print(n,len(x),abs(x).max())
 wavfile.write('out/%s.wav'%n,sr,(x*32767).astype(np.int16))
