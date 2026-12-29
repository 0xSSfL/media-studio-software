"""Raise only Si Taher's voice in S02 V3, using recovered original dry PCM.
Actual exact V3 baseline is preserved; all decoded samples outside 6 slots are identical.
"""
import zipfile,io,json,numpy as np,subprocess,pathlib,hashlib,math
from scipy.io import wavfile
P=pathlib.Path(__file__).resolve().parent
BASE=P.parent/'v3.mp4'; DAY=P.parent/'day2.zip'; ARCH=pathlib.Path('/tmp/s02audioarchive.zip'); SRC=pathlib.Path('/tmp/s02source.zip'); N=4196000;S=48000;START=4560000
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def db(x):return 20*math.log10(max(1e-12,float(x)))
def active(v):
 p=np.mean(v[:len(v)//960*960].reshape(-1,960,2)**2,axis=(1,2));gate=p>max(10**(-42/10),p.max()*10**(-22/10));return 10*math.log10(p[gate].mean())
def decode(f):return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(f),'-map','0:a:0','-f','s32le','-']),dtype='<i4').reshape(-1,2)
assert sha(BASE)=='b1a2a48fce6c6931fd06b53363c25660cbc29dec29c40a9106fb461b34c04cde'
with zipfile.ZipFile(DAY) as z:
 data=z.read('output/S02-dry.wav');dry_hash=hashlib.sha256(data).hexdigest();sr,dry=wavfile.read(io.BytesIO(data))
assert dry.shape==(N,2) and sr==S and dry.dtype==np.int16
dry=dry.astype(np.float64)/32768
with zipfile.ZipFile(ARCH) as z:m=json.loads(z.read('AUDIO-BALANCE-MANIFEST.json'))['scenes'][1]
assert m['original_whole_mix_gain']==1 and m['samples']==N
with zipfile.ZipFile(SRC) as z:sr,c31=wavfile.read(io.BytesIO(z.read('audio/D031-owner-corrected-48k.wav')))
assert sr==S and len(c31)==166883
c31=c31.astype(np.float64)/2**31
# AAC padded decode contains 352 pad samples beyond the container's exact duration. Keep exact intended 4,196,000.
base=decode(BASE)[:N].copy();assert len(base)==N
v=base.astype(np.float64)/2**31
d31_before=v[2584000:2750883,0]
assert np.corrcoef(d31_before,c31)[0,1]>.90
mask=np.zeros(N,bool);rows=[];peak_limit=10**(-1.5/20);before_levels=[];after_levels=[]
for c in m['cues']:
 if c['speaker']!='سي الطاهر':continue
 a=c['global_start_sample']-START;b=c['global_end_sample_exclusive']-START
 assert not mask[a:b].any();mask[a:b]=True
 d=dry[a:b].copy();prior=float(c['gain_db']);oldr=active(d);assert abs(oldr-c['before_active_dbfs'])<.002
 ramp=np.ones(b-a);edge=720;f=.5-.5*np.cos(np.linspace(0,np.pi,edge));ramp[:edge]=f;ramp[-edge:]=f[::-1]
 oldvoice=d*(1+ramp[:,None]*(10**(prior/20)-1))
 old=active(oldvoice);assert abs(old-c['after_active_dbfs'])<.01,(c['id'],old,c['after_active_dbfs'])
 corr=float(np.corrcoef(v[a:b,0],oldvoice[:,0])[0,1]); regression=float(np.sum(v[a:b,0]*oldvoice[:,0])/np.sum(oldvoice[:,0]**2));assert corr>.75 and .97<regression<1.03,(c['id'],corr,regression)
 target=-18.75;gain=np.clip(target-old,0,3.5)
 def delta(g):return oldvoice*ramp[:,None]*(10**(g/20)-1)
 ceiling=max(peak_limit,abs(v[a:b]).max())
 if abs(v[a:b]+delta(gain)).max()>ceiling:
  lo,hi=0,gain
  for _ in range(30):
   mid=(lo+hi)/2
   if abs(v[a:b]+delta(mid)).max()<=ceiling:lo=mid
   else:hi=mid
  gain=lo
 dlt=delta(gain);v[a:b]+=dlt;after=active(oldvoice+dlt)
 rows.append({'id':c['id'],'local_samples':[a,b],'before_dbfs':old,'after_dbfs':after,'gain_added_db':float(gain),'mixed_peak_dbfs':db(abs(v[a:b]).max()),'actual_prior_mix_dry_correlation':corr,'actual_prior_mix_dry_fitted_gain':regression})
 before_levels.append(old);after_levels.append(after)
assert len(rows)==6 and abs(v).max()<1
# Preserve full decoded AAC baseline in lossless 32-bit PCM, exact outside six slots.
wav=P/'S02-V3-Taher-raised.wav';out=np.rint(v*2**31).clip(-2**31,2**31-1).astype('<i4')
assert np.array_equal(out[~mask],base[~mask]) and not np.array_equal(out[mask],base[mask])
wavfile.write(wav,S,out)
_,check=wavfile.read(wav);assert np.array_equal(check[~mask],base[~mask])
assert np.array_equal(check[2584000:2750883],base[2584000:2750883])
aac=P/'S02-V3-Taher-raised.m4a'
subprocess.run(['ffmpeg','-v','error','-y','-i',str(wav),'-c:a','aac','-b:a','256k','-movie_timescale','48000','-movflags','+faststart',str(aac)],check=True)
new=decode(aac)[:N];assert len(new)==N
d31corr=float(np.corrcoef(new[2584000:2750883,0],base[2584000:2750883,0])[0,1]);assert d31corr>.995
slot_before=hashlib.sha256(base[mask].tobytes()).hexdigest();slot_after=hashlib.sha256(check[mask].tobytes()).hexdigest();assert slot_before!=slot_after
r={'source_video_sha256':sha(BASE),'source_dry_zip_sha256':sha(DAY),'source_original_dry_wav_sha256':dry_hash,'source_prior_balance_zip_sha256':sha(ARCH),'cue_changes':rows,'taher_median_before_dbfs':float(np.median(before_levels)),'taher_median_after_dbfs':float(np.median(after_levels)),'baseline_mix_peak_dbfs':db(abs(base.astype(np.float64)/2**31).max()),'new_mix_peak_dbfs':db(abs(v).max()),'changed_taher_slot_original_sha256':slot_before,'changed_taher_slot_corrected_sha256':slot_after,'decoded_non_target_samples_exact':True,'D031_original_corrected_voice_correlation':float(np.corrcoef(d31_before,c31)[0,1]),'D031_final_lossless_pcm_exact':True,'D031_final_AAC_correlation_to_approved_V3':d31corr,'samples':N,'duration_s':N/S,'wav_sha256':sha(wav),'aac_sha256':sha(aac),'no_audio_generated':True,'native_listening_certified':False}
(P/'S02-TAHER-RAISE-MANIFEST.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
