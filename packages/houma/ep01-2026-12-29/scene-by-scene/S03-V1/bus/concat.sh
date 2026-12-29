#!/usr/bin/env bash
set -euo pipefail
# Preserve first 96 packets of original third fragment, replacement starts f534.
if [ ! -f output-render/hd-0438-0534.mp4 ]; then
 ffmpeg -hide_banner -v error -y -i output-render/hd-0438-0656.mp4 -map 0:v:0 -c copy -frames:v 96 -video_track_timescale 12288 output-render/hd-0438-0534.mp4
fi
cat > output-render/concat.txt <<'LIST'
file 'hd-0000-0220.mp4'
file 'hd-0220-0438.mp4'
file 'hd-0438-0534.mp4'
file 'hd-0534-0656.mp4'
LIST
ffmpeg -hide_banner -v error -y -f concat -safe 0 -i output-render/concat.txt -map 0:v:0 -c copy -video_track_timescale 12288 Houma-S03-Bus-Picture-0000-0656.mp4
python verify_segment.py
