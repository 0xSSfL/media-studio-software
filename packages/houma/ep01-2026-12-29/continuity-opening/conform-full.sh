set -eu
candidate=../Houma-Invitation-Continuity.mp4
baseline=../../astra-revision/Houma-EP01-Invitation-Master.mp4
ffmpeg -v error -y -i "$candidate" -map 0:v:0 -an -c copy -video_track_timescale 12288 prefix.mp4
ffmpeg -v error -y -ss 212.75 -i "$baseline" -map 0:v:0 -an -c copy -video_track_timescale 12288 tail.mp4
printf "file 'prefix.mp4'\nfile 'tail.mp4'\n" > concat.txt
ffmpeg -v error -y -f concat -safe 0 -i concat.txt -i "$baseline" -map 0:v:0 -map 1:a:0 -c copy -video_track_timescale 12288 -movflags +faststart Houma-EP01-Continuity-Master.mp4
python - <<'PY'
from pathlib import Path
import json,subprocess as sp,hashlib
def packets(file):
 d=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_packets','-show_entries','packet=pts,dts,duration,data_hash','-show_data_hash','sha256','-of','json',file]))['packets']
 assert all(int(p['pts'])==i*512 and int(p['dts'])==i*512 and int(p['duration'])==512 for i,p in enumerate(d)),file
 return [p['data_hash'] for p in d]
def audio(file,decoded=False):
 return sp.check_output(['ffmpeg','-v','error','-i',file,'-map','0:a:0','-c:a','pcm_s16le' if decoded else 'copy','-f','hash','-hash','sha256','-']).decode().strip()
m='Houma-EP01-Continuity-Master.mp4';b='../../astra-revision/Houma-EP01-Invitation-Master.mp4';c='../Houma-Invitation-Continuity.mp4'
v,old,prefix=packets(m),packets(b),packets(c)
assert len(v)==len(old)==19256 and len(prefix)==5106
assert v[:5106]==prefix and v[5106:]==old[5106:]
assert audio(m)==audio(b) and audio(m,True)==audio(b,True)
report={'frames':len(v),'fps':24,'duration':len(v)/24,'prefix_matched':5106,'tail_matched':14150,'audio':audio(m),'decoded_audio':audio(m,True),'master_sha256':hashlib.sha256(Path(m).read_bytes()).hexdigest(),'master_size':Path(m).stat().st_size}
Path('full-verification.json').write_text(json.dumps(report,indent=2)); print(report,flush=True)
PY
ffmpeg -v error -xerror -threads 3 -i Houma-EP01-Continuity-Master.mp4 -f null -
ffmpeg -v error -y -threads 3 -i Houma-EP01-Continuity-Master.mp4 -map 0:v:0 -map 0:a:0 -c:v libx264 -preset veryfast -crf 26 -pix_fmt yuv420p -threads 5 -c:a copy -movflags +faststart Houma-EP01-Continuity-Review.mp4
ffmpeg -v error -xerror -threads 3 -i Houma-EP01-Continuity-Review.mp4 -f null -
ffprobe -v error -show_entries stream=nb_frames,duration,width,height,avg_frame_rate -of json Houma-EP01-Continuity-Review.mp4
sha256sum Houma-EP01-Continuity-{Master,Review}.mp4
