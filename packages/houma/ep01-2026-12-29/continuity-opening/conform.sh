set -eu
# Each original pick-up is a verified closed GOP boundary in the supplied master.
ffmpeg -v error -framerate 12 -i frames/%04d.jpg -ss 40 -i input.mp4 -filter_complex '[0:v]fps=24,format=yuv420p,setsar=1[a];[1:v]trim=end_frame=36,setpts=PTS-STARTPTS,setsar=1[b];[a][b]concat=n=2:v=1:a=0[v]' -map '[v]' -an -r 24 -frames:v 996 -c:v libx264 -threads 3 -crf 16 -profile:v baseline -preset veryfast -bf 0 -g 48 -video_track_timescale 12288 start.mp4
ffmpeg -v error -ss 41.5 -i input.mp4 -an -c:v copy -frames:v 1892 middle.mp4
ffmpeg -v error -ss 182.416667 -i input.mp4 -an -c:v copy -frames:v 102 boarding.mp4
ffmpeg -v error -ss 209.75 -i input.mp4 -an -c:v copy -frames:v 72 arrive.mp4
for src in start.mp4 middle.mp4 lane-picture.mp4 boarding.mp4 ride-picture.mp4 arrive.mp4;do echo "file '$src'"; done >cuts.txt
ffmpeg -v error -f concat -safe 0 -i cuts.txt -i input.mp4 -map 0:v -map 1:a -c copy -bsf:v 'setts=pts=N*512:dts=N*512:duration=512' -video_track_timescale 12288 -movflags +faststart Houma-Invitation-Continuity.mp4
ffprobe -v error -show_entries stream=duration,nb_frames,r_frame_rate Houma-Invitation-Continuity.mp4
ls -lh Houma-Invitation-Continuity.mp4
