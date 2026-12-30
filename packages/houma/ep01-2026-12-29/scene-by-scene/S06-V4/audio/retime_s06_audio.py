#!/usr/bin/env python3
"""S06 V3: native picture pace, exact original approved spoken samples.
Only D083→D084 and post-D085 dialogue-free intervals replaced, with
existing medina ambience and original nonmusical sound effects.
Inputs: --plan JSON; --base previous verified 48k stereo PCM; --ambient authorized existing medina asset.
Plan fields: before_farewell_added_frames, after_farewell_added_frames;
foley: list of {frame, kind:step|setdown|door|cloth, pan, gain?} in new frame coordinates.
"""
import argparse,json,hashlib,pathlib,subprocess,math
import numpy as np
from scipy import signal
from scipy.io import wavfile
S=48000; SPF=2000; OLD=1188

def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def dec(p):return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:a:0','-ar','48000','-ac','2','-f','f32le','-']),dtype='<f4').reshape(-1,2).copy()
def rms(x):return float(np.sqrt(np.mean(np.square(x,dtype=np.float64))))
def db(v):return 20*math.log10(max(float(v),1e-12))
def pcm(x):return np.round(np.clip(x,-.999999,.999999)*2147483647).astype(np.int32)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--plan',required=True);ap.add_argument('--base',required=True);ap.add_argument('--ambient',required=True);ap.add_argument('--original-receipt',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
 out=pathlib.Path(a.out);out.mkdir(exist_ok=True,parents=True);plan=json.loads(pathlib.Path(a.plan).read_text());old_receipt=json.loads(pathlib.Path(a.original_receipt).read_text());sr,base=wavfile.read(a.base);assert sr==S and base.shape==(OLD*SPF,2) and base.dtype==np.int32
 assert sha(a.base)==old_receipt['wav_sha256']
 delta=plan['before_farewell_added_frames']; tail=plan['after_farewell_added_frames'];n=OLD+delta+tail;assert delta>=0 and tail>=0
 # Source asset and proven production ambience settings; source is original
 # licensed field recording already in Studio archive. No external music.
 amb=signal.sosfilt(signal.butter(2,[120,1800],btype='bandpass',fs=S,output='sos'),dec(a.ambient),axis=0).astype(np.float64)
 off=85*S;orig=amb[off:off+OLD*SPF]; assert len(orig)==OLD*SPF
 amb=np.tanh(amb*(10**(-38/20))/max(rms(orig),1e-6)/.12)*.12
 # Keep exact archived voice-bearing PCM before/after gaps. The two silent
 # intervals can be longer; no rate/pitch/gain modification of any cue.
 old=base.astype(np.float64)/2**31
 result=np.zeros((n*SPF,2),np.float64);first=898*SPF;old_b=994*SPF;old_c=1138*SPF;new_b=(994+delta)*SPF;new_c=(1138+delta)*SPF
 result[:first]=old[:first];result[new_b:new_c]=old[old_b:old_c]
 def ambience_gap(lo,hi,offset):
  arr=amb[offset:offset+hi-lo].copy();assert len(arr)==hi-lo;result[lo:hi]=arr
 ambience_gap(first,new_b,off+first);ambience_gap(new_c,n*SPF,off+old_c)
 # Matched original Foley techniques, using nonmusical contact transients.
 rng=np.random.default_rng(1016+3)
 def noise(d,lo,hi,damp):
  n=max(1,int(S*d));t=np.arange(n)/S;v=signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=S,output='sos'),rng.normal(0,1,n));v*=np.minimum(t/.012,1)*np.exp(-damp*t);return v/max(np.max(abs(v)),1e-7)
 def thud(d=.18):
  t=np.arange(int(S*d))/S;return (np.sin(2*np.pi*74*t)*.5+np.sin(2*np.pi*146*t)*.18)*np.minimum(t/.008,1)*np.exp(-22*t)+noise(d,110,1250,17)*.32
 for ev in plan.get('foley',[]):
  f=float(ev['frame']);at=round(f*SPF);kind=ev['kind'];pan=float(ev.get('pan',0));assert first<=at<new_b or new_c<=at<n*SPF,ev
  defaults={'step':(.14,.031),'setdown':(.25,.047),'door':(.23,.04),'cloth':(.36,.027)};dur,g=defaults[kind];g=float(ev.get('gain',g));assert 0<=g<=.06 and -1<=pan<=1
  x=noise(dur,200,4800,7) if kind=='cloth' else thud(dur);end_limit=new_b if at<new_b else n*SPF;count=min(len(x),end_limit-at);st=x[:count,None]*g*np.array([1-pan*.35,1+pan*.35]);result[at:at+count]+=st
 # Blend only in action intervals, never across voice samples. Preserve actual
 # beginning-of-gap source ambience from V2 then blend into replacement.
 w=np.sin(np.linspace(0,np.pi/2,int(.04*S)))**2; k=len(w)
 result[first:first+k]=old[first:first+k]*(1-w[:,None])+result[first:first+k]*w[:,None]
 result[new_b-k:new_b]=result[new_b-k:new_b]*(1-w[:,None])+old[old_b-k:old_b]*w[:,None]
 result[new_c:new_c+k]=old[old_c:old_c+k]*(1-w[:,None])+result[new_c:new_c+k]*w[:,None]
 # Gentle final ambience exit for scene boundary; no dialogue fade.
 k=min(round(.35*S),n*SPF-new_c);result[-k:]*=(np.cos(np.linspace(0,np.pi/2,k))**2)[:,None]
 new=pcm(result);new[:first]=base[:first];new[new_b:new_c]=base[old_b:old_c]
 rows=[]
 for cue in old_receipt['approved_cues']:
  lo,hi=cue['samples_half_open'];offset=delta*SPF if lo>=old_b else 0;assert np.array_equal(base[lo:hi],new[lo+offset:hi+offset]),cue['id'];rows.append({'id':cue['id'],'old_samples':[lo,hi],'new_samples':[lo+offset,hi+offset],'pcm_exact':True,'gain_change_db':0,'pitch_or_speed_change':False})
 assert abs(new.astype(np.float64)/2**31).max()<.98
 wav=out/'S06-V3-audio.wav';aac=out/'S06-V3-audio.m4a';wavfile.write(wav,S,new)
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(wav),'-c:a','aac','-b:a','256k','-movie_timescale','48000','-movflags','+faststart',str(aac)],check=True)
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=duration_ts,time_base,sample_rate,channels','-of','json',str(aac)]))['streams'][0];assert int(probe['duration_ts'])==n*SPF and probe['time_base']=='1/48000'
 audio=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(aac),'-f','s32le','-']),dtype='<i4').reshape(-1,2)[:n*SPF];assert len(audio)==len(new)
 corr=float(np.corrcoef(audio.astype(np.float64).ravel(),new.astype(np.float64).ravel())[0,1]);assert corr>.999
 receipt={'frames':n,'duration':n/24,'audio_samples':n*SPF,'original_wav_sha256':sha(a.base),'existing_ambient_asset_sha256':sha(a.ambient),'unchanged_original_pcm_prefix_samples':first,'unchanged_retimed_voice_region_samples':[new_b,new_c],'original_voice_cues':rows,'before_farewell_added_frames':delta,'after_farewell_added_frames':tail,'foley':plan.get('foley',[]),'mix_peak_dbfs':db(abs(new.astype(np.float64)/2**31).max()),'gap_rms_dbfs':db(rms(new[first:new_b].astype(np.float64)/2**31)),'tail_rms_dbfs':db(rms(new[new_c:].astype(np.float64)/2**31)),'aac_correlation':corr,'wav_sha256':sha(wav),'aac_sha256':sha(aac),'new_tts_music_or_spend':False}
 (out/'S06-V3-AUDIO-RECEIPT.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
