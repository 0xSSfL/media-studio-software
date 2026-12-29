set -eu
# Bicycle in full, plus the bus ride, at the same frame numbers in both cuts.
ffmpeg -v error -ss 120.333333 -i input.mp4 -an -frames:v 2146 -c:v libx264 -threads 3 -preset ultrafast -crf 14 -bf 0 oldstreet.mp4 &
p=$!
ffmpeg -v error -ss 120.333333 -i Houma-Invitation-Continuity.mp4 -t 89.416667 -c:v copy -c:a aac -b:a 192k street.mp4
wait $p
bash compare.sh oldstreet.mp4 street.mp4 Houma-Street-Compare.mp4 2146
