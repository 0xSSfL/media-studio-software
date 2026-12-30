"""Recover approved S06 audio from existing archived exact mix, no generation or remix.
Exact 1188 frames @24 fps, 2,376,000 stereo PCM samples @48k.
"""
import zipfile,io,json,numpy as np,subprocess,pathlib,hashlib,math
from scipy.io import wavfile
P=pathlib.Path(__file__).resolve().parent
ARCH=pathlib.Path('/tmp/s02audioarchive.zip');DAY=pathlib.Path('/tmp/houma-restore/day2.zip');KIT=pathlib.Path('/tmp/houma-restore/s03-integration-kit.zip')
A=16696000; B=19072000; N=B-A; SR=48000
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def bsha(b):return hashlib.sha256(b).hexdigest()
def db(x):return 20*math.log10(max(float(x),1e-12))
def rms(x):return db(np.sqrt(np.mean(x*x)))
def active(v):
 q=np.mean(v[:len(v)//960*960].reshape(-1,960,2)**2,axis=(1,2));g=q>max(10**(-42/10),q.max()*10**(-22/10));return 10*math.log10(q[g].mean())
with zipfile.ZipFile(ARCH) as z:
 src=z.read('Houma-EP01-balanced-cafe-final.m4a'); prior=json.loads(z.read('AUDIO-BALANCE-MANIFEST.json'))['scenes'][5]
with zipfile.ZipFile(DAY) as z:
 dry_bytes=z.read('output/S06-dry.wav');sr,dry=wavfile.read(io.BytesIO(dry_bytes))
with zipfile.ZipFile(KIT) as z:
 foley_bytes=z.read('foley-day/S06-foley.wav');fs,foley=wavfile.read(io.BytesIO(foley_bytes));old=json.loads(z.read('mix-receipts/S06.json'));timeline=json.loads(z.read('day-timing/S06-timeline.json'));events=json.loads(z.read('foley-day/S06-foley.json'));license_manifest=json.loads(z.read('licensed-ambient-source-manifest.json'))
assert sr==fs==SR and dry.shape==foley.shape==(N,2) and prior['samples']==N==timeline['audio_samples']==old['samples']
assert prior['global_start_sample']==A and old['whole_mix_gain']==1
raw=subprocess.check_output(['ffmpeg','-v','error','-i','pipe:0','-map','0:a:0','-af',f'atrim=start_sample={A}:end_sample={B}','-f','s32le','-'],input=src)
base=np.frombuffer(raw,dtype='<i4').reshape(-1,2).copy();assert len(base)==N
mix=base.astype(np.float64)/2**31
dry=dry.astype(np.float64)/(2**(dry.dtype.itemsize*8-1));foley=foley.astype(np.float64)/(2**(foley.dtype.itemsize*8-1));adjusted=dry.copy()
for p in prior['cues']:
 a=p['global_start_sample']-A;b=p['global_end_sample_exclusive']-A;adjusted[a:b]*=10**(p['gain_db']/20)
res=mix-adjusted-foley
assert abs(rms(res)-old['ambience_rms_dbfs'])<.2
assert abs(rms(foley)-old['foley_rms_dbfs'])<.002
assert abs(rms(mix)-prior['after']['rms_dbfs'])<.1
rows=[]
for c,p in zip(timeline['cues'],prior['cues']):
 assert c['id']==p['id'];a=c['start_sample'];b=a+c['sample_count_48k'];assert a+A==p['global_start_sample'] and b+A==p['global_end_sample_exclusive']
 speech=dry[a:b];level=active(speech);assert abs(level-p['before_active_dbfs'])<.002
 rows.append({'id':c['id'],'speaker':c['speaker'],'direction':c['direction'],'samples_half_open':[a,b],'active_speech_dbfs':level,'mixed_dry_correlation':float(np.corrcoef(mix[a:b,0],speech[:,0])[0,1]),'archived_gain_db':p['gain_db'],'new_gain_change_db':0})
# Preserve approved actor levels and natural differences; measure instead of automatically remixing.
amin=[r['active_speech_dbfs'] for r in rows if r['speaker']=='أمين' ];hamza=[r['active_speech_dbfs'] for r in rows if r['speaker']=='حمزة']
gap=abs(float(np.median(amin))-float(np.median(hamza)));assert gap<3.5
wav=P/'S06-approved-audio.wav';wavfile.write(wav,SR,base);_,check=wavfile.read(wav);assert np.array_equal(check,base)
aac=P/'S06-approved-audio.m4a'
subprocess.run(['ffmpeg','-v','error','-y','-i',str(wav),'-c:a','aac','-b:a','256k','-movie_timescale','48000','-movflags','+faststart',str(aac)],check=True)
q=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=duration_ts,time_base,sample_rate,channels','-of','json',str(aac)]))['streams'][0];assert int(q['duration_ts'])==N and q['time_base']=='1/48000'
out=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(aac),'-f','s32le','-']),dtype='<i4').reshape(-1,2)[:N];assert len(out)==N
corr=float(np.corrcoef(out.astype(np.float64).ravel(),base.astype(np.float64).ravel())[0,1]);assert corr>.999
receipt={'scene':6,'frames':1188,'fps':24,'duration_s':N/SR,'samples':N,'global_samples_half_open':[A,B],'source_archive_sha256':sha(ARCH),'source_archived_mix_aac_sha256':bsha(src),'source_day_archive_sha256':sha(DAY),'source_dry_wav_sha256':bsha(dry_bytes),'source_integration_kit_sha256':sha(KIT),'source_foley_wav_sha256':bsha(foley_bytes),'approved_cues':rows,'amin_conversational_median_dbfs':float(np.median(amin)),'hamza_conversational_median_dbfs':float(np.median(hamza)),'actor_active_level_gap_db':gap,'baseline_mix_rms_dbfs':rms(mix),'mix_peak_dbfs':db(abs(mix).max()),'residual_estimated_ambience_rms_dbfs':rms(res),'original_ambience_rms_dbfs':old['ambience_rms_dbfs'],'original_ambience_sources':old['bed_sources'],'original_foley':events,'foley_rms_dbfs':rms(foley),'no_generation_or_level_changes':True,'wav_decoded_exact_archived_aac_excerpt':True,'decoded_aac_correlation':corr,'wav_sha256':sha(wav),'aac_sha256':sha(aac),'native_listening_certification':False}
(P/'S06-AUDIO-RECEIPT.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');print(json.dumps(receipt,ensure_ascii=False,indent=2))
