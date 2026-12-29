set -eu
python verify.py > verified.log
ffmpeg -xerror -v error -y -threads 3 -i Houma-EP01-Invitation-Master.mp4 -map 0:v:0 -map 0:a:0 -c:v libx264 -preset veryfast -crf 26 -pix_fmt yuv420p -threads 5 -c:a copy -movflags +faststart Houma-EP01-Invitation-Review.mp4
ffprobe -v error -show_entries stream=nb_frames,duration,width,height,avg_frame_rate Houma-EP01-Invitation-Review.mp4
ffmpeg -v error -xerror -threads 4 -i Houma-EP01-Invitation-Review.mp4 -f null -
ffmpeg -v error -i Houma-EP01-Invitation-Review.mp4 -map 0:a -c copy -f hash -hash sha256 -
sha256sum Houma-EP01-Invitation-*.mp4
