#!/bin/bash
set -euo pipefail
OLD=../s03-bus-v3/Houma-S03-Bus-V3-Picture-0000-0656.mp4
ffmpeg -v error -y -i "$OLD" -map 0:v -c copy -frames:v 102 -video_track_timescale 12288 output-render/OLD-0000-0102.mp4
ffmpeg -v error -y -ss 23.833333333 -i "$OLD" -map 0:v -c copy -frames:v 40 -video_track_timescale 12288 output-render/OLD-0572-0612.mp4
ffmpeg -v error -y -i output-render/hd-0442-0656.mp4 -map 0:v -c copy -frames:v 130 -video_track_timescale 12288 output-render/NEW-0442-0572.mp4
ffmpeg -v error -y -ss 7.083333333 -i output-render/hd-0442-0656.mp4 -map 0:v -c copy -frames:v 44 -video_track_timescale 12288 output-render/NEW-0612-0656.mp4
cat > output-render/concat-v4.txt <<'LIST'
file 'OLD-0000-0102.mp4'
file 'hd-0102-0272.mp4'
file 'hd-0272-0442.mp4'
file 'NEW-0442-0572.mp4'
file 'OLD-0572-0612.mp4'
file 'NEW-0612-0656.mp4'
LIST
ffmpeg -v error -y -f concat -safe 0 -i output-render/concat-v4.txt -map 0:v -c copy -video_track_timescale 12288 Houma-S03-Bus-V4-Picture-0000-0656.mp4
python verify_v4.py
