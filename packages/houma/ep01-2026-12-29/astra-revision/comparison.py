import subprocess as sp
# Each boundary is a film-frame pair, both sides sampled from the same time.
windows=[(252,323),(456,602),(712,912),(1494,1576),(1872,2024),(2280,2370),(2886,3021),(3994,4093),(4820,4966)]
base='Houma-EP01-Invitation-Master.mp4'
cmd=['ffmpeg','-v','error','-y'];args=[];links=''
for i,(a,b) in enumerate(windows):
 for k,file in enumerate(['master.mp4',base]):
  cmd+=['-threads','1','-ss',str(a/24),'-t',str((b-a)/24),'-i',file]
  args.append(f'[{2*i+k}:v]trim=end_frame={b-a},setpts=PTS-STARTPTS,scale=768:432:flags=lanczos,setsar=1[v{i}{k}]')
 args.append(f'[{2*i}:a]atrim=end_sample={(b-a)*2000},asetpts=PTS-STARTPTS[a{i}]')
 args.append(f"[v{i}0][v{i}1]hstack,pad=1536:482:0:50:0x201d19,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='PREVIOUS':fontsize=20:fontcolor=0xcdbeb2:x=20:y=13,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='REVISED':fontsize=20:fontcolor=0x88e2cd:x=790:y=13,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='EP01   /   {a/24:06.2f}s':fontsize=18:fontcolor=white:x=1352:y=14[p{i}]")
 links+=f'[p{i}][a{i}]'
args.append(links+f'concat=n={len(windows)}:v=1:a=1[v][a]')
sp.run(cmd+['-filter_complex_threads','2','-filter_complex',';'.join(args),'-map','[v]','-map','[a]','-r','24','-fps_mode','cfr','-c:v','libx264','-crf','16','-preset','veryfast','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','faststart','Houma-EP01-Invitation-Compare.mp4'],check=True)
print('expected',sum(b-a for a,b in windows))
