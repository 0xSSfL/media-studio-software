#!/bin/bash
set -euo pipefail
OLD=../s03-bus-v2/Houma-S03-Bus-V2-Picture-0000-0656.mp4
ffmpeg -v error -y -i "$OLD" -map 0:v -c copy -frames:v 102 -video_track_timescale 12288 output-render/OLD-0000-0102.mp4
cat > output-render/concat-v3.txt <<'LIST'
file 'OLD-0000-0102.mp4'
file 'hd-0102-0272.mp4'
file 'hd-0272-0442.mp4'
file 'hd-0442-0656.mp4'
LIST
ffmpeg -v error -y -f concat -safe 0 -i output-render/concat-v3.txt -map 0:v -c copy -video_track_timescale 12288 Houma-S03-Bus-V3-Picture-0000-0656.mp4
python verify_v3.py
