set -eu
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p day
python daybuild.py
for k in 608 982 1356 1730;do
 end=$((k+374)); if [ "$end" -gt 2098 ]; then end=2098;fi
 python dayrender.py 2 "$k" "$end" >day/lane$k.log 2>&1 &
done
wait
for s in day/2-*.mp4; do echo "file '$s'";done >lane.txt
ffmpeg -loglevel error -f concat -safe 0 -i lane.txt -c copy lane-picture.mp4
