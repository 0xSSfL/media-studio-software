#!/bin/bash
set -euo pipefail
OLD=baseline/Houma-S04-Workplace-V1-Picture.mp4
extract() { local start=$1; local end=$2; local target=$3; local ts; ts=$(python -c "print($start/24)"); ffmpeg -v error -xerror -y -ss "$ts" -i "$OLD" -map 0:v -c copy -frames:v "$((end-start))" -video_track_timescale 12288 "$target"; }
extract 96 259 output-render/OLD-0096-0259.mp4
extract 322 862 output-render/OLD-0322-0862.mp4
extract 1436 1724 output-render/OLD-1436-1724.mp4
extract 1964 2005 output-render/OLD-1964-2005.mp4
cat > output-render/concat.txt <<'LIST'
file 'hd-0000-0096.mp4'
file 'OLD-0096-0259.mp4'
file 'hd-0259-0322.mp4'
file 'OLD-0322-0862.mp4'
file 'hd-0862-1140.mp4'
file 'hd-1140-1436.mp4'
file 'OLD-1436-1724.mp4'
file 'hd-1724-1964.mp4'
file 'OLD-1964-2005.mp4'
LIST
ffmpeg -v error -xerror -y -f concat -safe 0 -i output-render/concat.txt -map 0:v -c copy -video_track_timescale 12288 Houma-S04-Workplace-V2-Picture.mp4
python verify_s04_v2.py
