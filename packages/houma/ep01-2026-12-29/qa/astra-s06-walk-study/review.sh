set -eu
V=../s06-final-v4/Houma-S06-Review-V4.mp4
echo "216bb2363d546945cadad65bba68890e713b16f296591642a864cf634bd3b44b  $V" | sha256sum -c -
ffmpeg -loglevel error -y -ss 53.75 -i "$V" -i right1324.mp4 -filter_complex "[0:v]trim=end_frame=34,setpts=PTS-STARTPTS,setsar=1[p];[1:v]setsar=1[q];[p][q]concat=n=2:v=1:a=0,fps=24[v]" -map '[v]' -map 0:a -c:a copy -c:v libx264 -preset veryfast -bf 0 -threads 2 -crf 16 -movflags +faststart -t 5 S06-pavement-study.mp4
ffmpeg -loglevel error -y -ss 53.75 -i "$V" -i S06-pavement-study.mp4 -filter_complex "
[0:v]scale=800:450,pad=800:492:0:42,drawtext=text='V4':fontcolor=white:x=15:y=8:fontsize=23[a];
[1:v]scale=800:450,pad=800:492:0:42,drawtext=text='Walk study':fontcolor=white:x=15:y=8:fontsize=23[b];
[a][b]hstack=inputs=2:shortest=1,fps=24[v]" -map '[v]' -map 1:a -c:a copy -c:v libx264 -bf 0 -threads 3 -crf 16 -preset veryfast -pix_fmt yuv420p -movflags +faststart -t 5 S06-pavement-compare.mp4
for f in S06-pavement-*.mp4;do ffprobe -v error -count_frames -show_entries stream=nb_read_frames,width,height,avg_frame_rate,duration -of compact "$f";ffmpeg -v error -xerror -i "$f" -f null -;done
python -B qa.py > checks.json
