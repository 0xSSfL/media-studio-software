"""Recover exact existing S07 balanced audio (not a fresh mix or new voice generation)."""
import pathlib,zipfile,json,hashlib,subprocess,math
import numpy as np
from scipy.io import wavfile
P=pathlib.Path(__file__).resolve().parent
ROOT=P.parent/'recovered-houma-ep01-production/integration/evening-premix/S07'
ARCH=pathlib.Path('/tmp/s02audioarchive.zip')
SR=48000; A=19072000; N=2640000; B=A+N
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def bsha(b):return hashlib.sha256(b).hexdigest()
def db(x):return 20*math.log10(max(float(x),1e-12))
def rms(x):return db(np.sqrt(np.mean(x*x)))
def active(v):
    q=np.mean(v[:len(v)//960*960].reshape(-1,960,2)**2,axis=(1,2))
    g=q>max(10**(-42/10),q.max()*10**(-22/10))
    return 10*math.log10(q[g].mean())
def read_stem(name):
    sr,data=wavfile.read(ROOT/name)
    assert sr==SR and data.shape==(N,2)
    return data.astype(np.float64)/(2**(data.dtype.itemsize*8-1))
with zipfile.ZipFile(ARCH) as z:
    src=z.read('Houma-EP01-balanced-cafe-final.m4a')
    prior=json.loads(z.read('AUDIO-BALANCE-MANIFEST.json'))['scenes'][6]
assert prior['scene']==7 and prior['global_start_sample']==A and prior['samples']==N
raw=subprocess.check_output(['ffmpeg','-v','error','-i','pipe:0','-map','0:a:0','-af',f'atrim=start_sample={A}:end_sample={B}','-f','s32le','-'],input=src)
base=np.frombuffer(raw,dtype='<i4').reshape(-1,2).copy()
assert len(base)==N
mix=base.astype(np.float64)/2**31
assert abs(rms(mix)-prior['after']['rms_dbfs'])<.1
dry=read_stem('dry-aligned.wav'); ambient=read_stem('ambient-stem.wav'); foley=read_stem('foley-stem.wav')
old=json.loads((ROOT/'mix-receipt.json').read_text())
rows=[]
for p in prior['cues']:
    a=p['global_start_sample']-A;b=p['global_end_sample_exclusive']-A
    assert 0<=a<b<=N
    speech=dry[a:b]
    rows.append({'id':p['id'],'speaker':p['speaker'],'samples_half_open':[a,b],'time_s':[a/SR,b/SR],'archived_before_dbfs':p['before_active_dbfs'],'archived_after_dbfs':p['after_active_dbfs'],'archived_gain_db':p['gain_db'],'premix_dry_active_dbfs':active(speech),'mix_dry_correlation':float(np.corrcoef(mix[a:b,0],speech[:,0])[0,1]),'new_gain_change_db':0})
wav=P/'S07-approved-audio.wav';wavfile.write(wav,SR,base);_,check=wavfile.read(wav);assert np.array_equal(check,base)
aac=P/'S07-approved-audio.m4a'
subprocess.run(['ffmpeg','-v','error','-y','-i',str(wav),'-c:a','aac','-b:a','256k','-movie_timescale','48000','-movflags','+faststart',str(aac)],check=True)
q=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=duration_ts,time_base,sample_rate,channels','-of','json',str(aac)]))['streams'][0]
assert int(q['duration_ts'])==N and q['time_base']=='1/48000'
out=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(aac),'-f','s32le','-']),dtype='<i4').reshape(-1,2)[:N]
assert len(out)==N
corr=float(np.corrcoef(out.astype(np.float64).ravel(),base.astype(np.float64).ravel())[0,1]);assert corr>.999
receipt={'scene':7,'frames':1320,'fps':24,'duration_s':55,'samples':N,'global_samples_half_open':[A,B],'source_archive_sha256':sha(ARCH),'source_archived_mix_aac_sha256':bsha(src),'premix_sources':{f.name:sha(f) for f in ROOT.iterdir() if f.is_file()},'approved_cues':rows,'mix_rms_dbfs':rms(mix),'mix_peak_dbfs':db(abs(mix).max()),'original_mix_receipt':old,'no_generation_or_level_changes':True,'wav_decoded_exact_archived_aac_excerpt':True,'decoded_aac_correlation':corr,'wav_sha256':sha(wav),'aac_sha256':sha(aac),'native_listening_certification':False}
(P/'S07-AUDIO-RECEIPT.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n'); print(json.dumps(receipt,ensure_ascii=False,indent=2))
