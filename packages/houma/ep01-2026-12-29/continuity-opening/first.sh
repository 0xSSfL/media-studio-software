set -eu
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python build.py
for i in 0 120 240 360; do python morning.py "$i" "$((i+120))" > "$i.log" 2>&1 & done
wait
test "$(find frames -name '*.jpg'|wc -l)" = 480
test "$(find frames -name '*.json'|wc -l)" = 4
ffmpeg -nostdin -v error -framerate 12 -i frames/%04d.jpg -i input.mp4 -map 0:v -map 1:a -vf 'fps=24,format=yuv420p' -t 40 -c:v libx264 -preset veryfast -crf 15 -threads 4 -g 48 -bf 0 -c:a copy -movflags +faststart Houma-Opening-Chair.mp4
bash compare.sh input.mp4 Houma-Opening-Chair.mp4 Opening-Compare.mp4 960
