"""Targeted level correction only: retain original voice and timing, add gain to isolated speech rather than entire mix."""
import json,pathlib,subprocess,hashlib,numpy as np
from scipy.io import wavfile
P=pathlib.Path(__file__).resolve().parent
ROOT=P.parent/'recovered-houma-ep01-production/integration/evening-premix/S07'
receipt=json.loads((P/'S07-AUDIO-RECEIPT.json').read_text())
SR,base=wavfile.read(P/'S07-approved-audio.wav');sr,dry=wavfile.read(ROOT/'dry-aligned.wav')
assert SR==sr==48000 and len(base)==len(dry)==2640000
x=base.astype(np.float64)/2**31;d=dry.astype(np.float64)/2**31; y=x.copy()
gains={'D092':2.0,'D094':4.0,'D096':4.0}
def active(v):
    q=np.mean(v[:len(v)//960*960].reshape(-1,960,2)**2,axis=(1,2))
    g=q>max(10**(-42/10),q.max()*10**(-22/10))
    return float(10*np.log10(q[g].mean()))
def peak(v):return float(20*np.log10(abs(v).max()))
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
rows=[]
for c in receipt['approved_cues']:
    a,b=c['samples_half_open'];cue=c['id']
    if cue not in gains:continue
    g=gains[cue]; part=d[a:b]*receipt['original_mix_receipt']['whole_mix_gain']*10**(c['archived_gain_db']/20)
    fade=np.ones(b-a);F=480;fade[:F]=np.linspace(0,1,F);fade[-F:]=np.linspace(1,0,F)
    y[a:b]+=(10**(g/20)-1)*part*fade[:,None]
    rows.append({'id':cue,'additional_dry_gain_db':g,'before_active_mix_dbfs':active(x[a:b]),'after_active_mix_dbfs':active(y[a:b]),'before_peak_dbfs':peak(x[a:b]),'after_peak_dbfs':peak(y[a:b]),'samples_half_open':[a,b]})
assert peak(y)<=-1.45
out=np.round(y*2**31).astype(np.int32)
mask=np.ones(len(base),dtype=bool)
for c in rows:a,b=c['samples_half_open'];mask[a:b]=False
assert np.array_equal(out[mask],base[mask])
wav=P/'S07-balanced-audio.wav';wavfile.write(wav,SR,out)
aac=P/'S07-balanced-audio.m4a';subprocess.run(['ffmpeg','-v','error','-y','-i',str(wav),'-c:a','aac','-b:a','256k','-movie_timescale','48000','-movflags','+faststart',str(aac)],check=True)
z=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(aac),'-f','s32le','-']),dtype='<i4').reshape(-1,2)[:len(out)]
corr=float(np.corrcoef(z.astype(float).ravel(),out.astype(float).ravel())[0,1]);assert corr>.999
q=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=duration_ts,time_base','-of','json',str(aac)]))['streams'][0]
assert int(q['duration_ts'])==len(base) and q['time_base']=='1/48000'
result={'scene':7,'samples':len(base),'targeted_voice_balance_only':True,'new_voice_generation':False,'original_mix_sha256':sha(P/'S07-approved-audio.wav'),'exact_unmodified_pcm_outside_cues':True,'original_ambient_foley_unchanged_in_mix':True,'rows':rows,'peak_dbfs':peak(y),'aac_decoded_correlation':corr,'wav_sha256':sha(wav),'aac_sha256':sha(aac),'native_listening_certified':False}
(P/'S07-TARGETED-BALANCE.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
