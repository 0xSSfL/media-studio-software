set -eu
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python daybuild.py
for k in 102 287 472;do
 end=$((k+185)); if [ "$end" -gt 656 ]; then end=656;fi
 python dayrender.py 3 "$k" "$end" >day/bus$k.log 2>&1 &
done
wait
for s in day/3-*.mp4; do echo "file '$s'";done >ride.txt
ffmpeg -loglevel error -f concat -safe 0 -i ride.txt -c copy ride-picture.mp4
