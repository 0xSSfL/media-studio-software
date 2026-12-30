set -eu
export OPENBLAS_NUM_THREADS=1
python -B -c "from finish import mux;mux('out/3-picture.mp4','out/3.wav','out/S03-R1b.mp4')"
python -B finish.py 4 master
mv out/S04-R1.mp4 out/S04-R1c.mp4
mv out/Houma-EP01-S01-S06-R1.mp4 out/Houma-EP01-S01-S06-R1c-HQ.mp4
ffmpeg -loglevel error -threads 3 -i out/Houma-EP01-S01-S06-R1c-HQ.mp4 -map 0 -c:v libx264 -crf 18 -preset veryfast -threads 7 -g 120 -pix_fmt yuv420p -maxrate 1750k -bufsize 3300k -c:a copy -movflags +faststart -movie_timescale 48000 out/Houma-EP01-S01-S06-R1c.mp4
