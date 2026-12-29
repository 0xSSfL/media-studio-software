set -eu
test "$(find frames -name '*.jpg' |wc -l)" = 1140
ffmpeg -v error -y -framerate 12 -start_number 0 -i frames/%04d.jpg -vf 'fps=24,format=yuv420p' -frames:v 2280 -an -c:v libx264 -profile:v baseline -level:v 3.1 -preset veryfast -crf 16 -threads 3 -g 48 -bf 0 -video_track_timescale 12288 S01.mp4
for src in S01.mp4 day/2-*.mp4 day/3-*.mp4;do echo "file '$src'"; done > prefix.txt
test "$(wc -l <prefix.txt)" = 6
ffmpeg -v error -y -f concat -safe 0 -i prefix.txt -c copy -an -video_track_timescale 12288 first-three.mp4
# All 14,150 later frames are stream-copied from the approved input edit.
ffmpeg -v error -y -ss 212.75 -i master.mp4 -map 0:v:0 -c copy -an -video_track_timescale 12288 remaining.mp4
printf "file 'first-three.mp4'\nfile 'remaining.mp4'\n" > join.txt
ffmpeg -v error -y -f concat -safe 0 -i join.txt -i master.mp4 -map 0:v -map 1:a:0 -c copy -video_track_timescale 12288 -movflags +faststart Houma-EP01-Invitation-Master.mp4
ffmpeg -v error -y -i first-three.mp4 -i master.mp4 -map 0:v -map 1:a:0 -c copy -t 212.75 -movflags +faststart Houma-EP01-Invitation-Opening.mp4
for i in first-three.mp4 remaining.mp4 Houma-EP01-Invitation-Master.mp4;do ffprobe -v error -show_entries stream=nb_frames,duration,time_base "$i";done
