#!/usr/bin/env bash
# extract-scenes.sh — download a video, extract scene-change frames,
# build contact sheets, and zip them (video itself excluded from the zip).
#
# Usage: extract-scenes.sh <url> <output-dir> [report.md]
#        extract-scenes.sh --help
#
# Environment:
#   YT_DLP           yt-dlp command/path (default: yt-dlp on PATH).
#                    The yt-dlp binary is NOT bundled with this package;
#                    install the pinned release documented in README.md.
#   SCENE_THRESHOLD  ffmpeg scene score threshold (default: 0.35)
#   MAX_HEIGHT       max download height (default: 720)
#
# Stdout (success): one JSON object {"scenes":N,"zip":"...","video":"..."}
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: extract-scenes.sh <url> <output-dir> [report.md]
       extract-scenes.sh --help

Downloads <=720p video (yt-dlp), extracts scene-change frames (ffmpeg),
builds 5x6 contact sheets, zips scenes+report beside <output-dir>.
Env: YT_DLP (default: yt-dlp), SCENE_THRESHOLD (0.35), MAX_HEIGHT (720).
EOF
}

case "${1:-}" in
  -h|--help) usage; exit 0 ;;
esac
if [ $# -lt 2 ] || [ $# -gt 3 ]; then
  echo "error: expected <url> <output-dir> [report.md]" >&2
  usage >&2
  exit 2
fi

URL="$1"; OUT="$2"; REPORT="${3:-}"
YT_DLP="${YT_DLP:-yt-dlp}"
SCENE_THRESHOLD="${SCENE_THRESHOLD:-0.35}"
MAX_HEIGHT="${MAX_HEIGHT:-720}"

for dep in ffmpeg zip; do
  command -v "$dep" >/dev/null 2>&1 || { echo "error: $dep not found on PATH" >&2; exit 1; }
done
# YT_DLP may be a path to the standalone release (run via python3) or a command.
if [ -f "$YT_DLP" ]; then
  YTDLP_CMD=(python3 "$YT_DLP")
elif command -v "$YT_DLP" >/dev/null 2>&1; then
  YTDLP_CMD=("$YT_DLP")
else
  echo "error: yt-dlp not found (YT_DLP=$YT_DLP); see README.md for the pinned download" >&2
  exit 1
fi
if [ -n "$REPORT" ] && [ ! -f "$REPORT" ]; then
  echo "error: report file not found: $REPORT" >&2
  exit 1
fi

mkdir -p "$OUT/scenes/extracted"
nice -n 19 "${YTDLP_CMD[@]}" --js-runtimes node \
  -f "bv*[height<=$MAX_HEIGHT]+ba/b[height<=$MAX_HEIGHT]/b" \
  --merge-output-format mp4 -o "$OUT/video.%(ext)s" "$URL"
VIDEO="$(ls "$OUT"/video.* 2>/dev/null | head -1 || true)"
[ -n "$VIDEO" ] || { echo "error: download produced no video file in $OUT" >&2; exit 1; }

nice -n 19 ffmpeg -threads 1 -i "$VIDEO" \
  -vf "select='gt(scene,$SCENE_THRESHOLD)',scale=640:-1" -fps_mode vfr -q:v 3 \
  "$OUT/scenes/extracted/scene-%04d.jpg" 2>"$OUT/scenes/ffmpeg.log"
COUNT="$(find "$OUT/scenes/extracted" -name 'scene-*.jpg' | wc -l | tr -d ' ')"
if [ "$COUNT" -gt 0 ]; then
  # contact sheets: 5x6 grids
  nice -n 19 ffmpeg -threads 1 -framerate 1 -i "$OUT/scenes/extracted/scene-%04d.jpg" \
    -vf "scale=320:180,tile=5x6:margin=4:padding=4" -q:v 3 \
    "$OUT/scenes/contact-sheet-%02d.jpg" -y 2>>"$OUT/scenes/ffmpeg.log"
fi
[ -n "$REPORT" ] && cp "$REPORT" "$OUT/"
ZIP="$(dirname "$OUT")/$(basename "$OUT")-scenes-analytics.zip"
(cd "$(dirname "$OUT")" && zip -qr "$ZIP" "$(basename "$OUT")" -x "$(basename "$OUT")/video.*")
printf '{"scenes": %s, "zip": "%s", "video": "%s"}\n' "$COUNT" "$ZIP" "$VIDEO"
