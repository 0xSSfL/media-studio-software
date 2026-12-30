#!/bin/bash
# Use only inside a fresh private work directory with the indexed inputs in in/.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 WORKERS=${WORKERS:-5}
test ! -d out
mkdir -p out qa
python - <<'PY'
import hashlib,json,pathlib
for n,k in json.load(open('inputs.json')).items():
 if n in ['7.mp4','movement.zip','mix.zip']:continue
 assert hashlib.sha256(pathlib.Path('in',n).read_bytes()).hexdigest()==k['sha256'],n
PY
python recover.py 1 2 3 4 5 6
(cd src/2 && python -B prepare_dry.py && cp output/S02-D031-corrected-dry-recovered.wav new-dry.wav)
python -B picture.py 2 1010:1131 1182:1292 1379:1541 1587:1691
python -B picture.py 3 49:572
python -B picture.py 4 870:1424 1734:1802
python -B picture.py 5 356:459 577:1237
python -B picture.py 6 0:24 827:862 928:957
python sound.py > qa/sound.txt
python -B finish.py 1 2 3 5 6
bash delivery.sh
python -B check.py
