#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p frames corrections day
python build.py
python daybuild.py
if [ "${1:-check}" = check ]; then
 python look.py restored 0 3.2 7.58 9 11.42 15 16.33 18 19.67 21 21.42 22.5 22.75 23.7 31.42 32.66
 python daylook.py s02 610 640 699 851 1341 1484 1572 1714 2055
 python daylook.py s03 102 166 355 490 513 570 598 618 654
 exit
fi
echo '64b029d38493fafcd2c590479b141b8251e80d1c986cd87a7f727179fe8b0c8a  input.mp4' |sha256sum -c -
bash first.sh
bash lane.sh
bash bus.sh
bash conform.sh
bash pair.sh
python verify.py
