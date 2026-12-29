#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
test "$(find frames -name '*.jpg' | wc -l)" = 903
# Baseline master first 474 decoded pictures copied losslessly, full-range
# native YUVj420p; no RGB/limited-range conversion.
if [ ! -f prefix-lossless.mp4 ];then
 ffmpeg -v error -y -i baseline.mp4 -map 0:v -frames:v 474 -an -c:v libx264 -crf 0 -preset ultrafast -pix_fmt yuvj420p -color_range pc -threads 2 prefix-lossless.mp4
fi
ffmpeg -v error -y -framerate 12 -start_number 237 -i frames/%04d.jpg -vf 'fps=24,format=yuvj420p' -frames:v 1806 -an -c:v libx264 -preset veryfast -bf 0 -g 48 -crf 17 -threads 2 -pix_fmt yuvj420p -color_range pc -movflags +faststart revised-tail.mp4
printf "file 'prefix-lossless.mp4'\nfile 'revised-tail.mp4'\n" > concat-pictures.txt
ffmpeg -v error -y -f concat -safe 0 -i concat-pictures.txt -an -map 0:v -c:v copy -movflags +faststart S01-Dot-QA-Repair-Picture.mp4
ffmpeg -v error -i S01-Dot-QA-Repair-Picture.mp4 -f null -
ffprobe -v error -show_entries stream=index,codec_name,width,height,nb_frames,duration,r_frame_rate,color_range -of json S01-Dot-QA-Repair-Picture.mp4 > delivery-probe.json
ffmpeg -v error -i baseline.mp4 -map 0:v -frames:v 474 -f framemd5 - | grep -v '^#' | awk -F, '{gsub(/ /,"",$6);print $6}' > prefix-baseline.md5
ffmpeg -v error -i S01-Dot-QA-Repair-Picture.mp4 -map 0:v -frames:v 474 -f framemd5 - | grep -v '^#' | awk -F, '{gsub(/ /,"",$6);print $6}' > prefix-final.md5
cmp prefix-baseline.md5 prefix-final.md5
test "$(wc -l < prefix-final.md5)" = 474
python - <<'PY'
import json
d=json.load(open('delivery-probe.json'))['streams'];assert len(d)==1 and int(d[0]['nb_frames'])==2280 and float(d[0]['duration'])==95 and d[0]['width']==1280 and d[0]['height']==720
PY
ffmpeg -v error -i S01-Dot-QA-Repair-Picture.mp4 -vf 'fps=1/3,scale=320:180,tile=8x4' -frames:v 1 -y actual-sheet.jpg
