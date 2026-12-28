#!/usr/bin/env bash
# Run from this script's own distribution. Outputs are isolated by design.
set -euo pipefail
src=$(realpath "${1:?Provide the original V2 no-duvet Blender file or its exact ZIP}")
dest=${2:?Provide a new output directory}
mode=${3:-check}
here=$(cd "$(dirname "$0")" && pwd)
mkdir "$dest"
cd "$dest"
for p in common.py pose.py bake.py audit.py quick.py report.py render.py finish.py clean.py; do cp "$here/$p" .; done
if [[ "$src" == *.zip ]]; then
  python3 - "$src" <<'PY'
import sys,zipfile
from pathlib import Path
with zipfile.ZipFile(sys.argv[1]) as z:
 data=z.read('output/HOUMA-RISE-TEMP-RIG-BODY-ACTION-NO-DUVET-DIAGNOSTIC.blend')
 Path('input.blend').write_bytes(data)
PY
  src="$PWD/input.blend"
fi
test "$(sha256sum "$src"|cut -d' ' -f1)" = ef2197a096892724b304c46d4f162ed2a92ea64d18f7300cb55edac4a9a46282
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 FILE=AMIN-WAKE-GRASP-DISMISS.blend
run_blender_step() { blender --background --factory-startup --disable-autoexec -t 4 "$1" --python-exit-code 1 -P "$2"; }
run_blender_step "$src" bake.py > bake.log 2>&1
run_blender_step "$FILE" quick.py > quick.log 2>&1
echo 'Reopened 27 motion witnesses. See quick.json.'
if [[ "$mode" == check ]]; then exit 0; fi
export LOG=final.ndjson QA=220:475.1:0.5
run_blender_step "$FILE" audit.py > audit.log 2>&1
python3 report.py final.ndjson > final.txt
if [[ "$mode" == audit ]]; then exit 0; fi
test "$mode" = film
test -x "${OIDN_BIN:?Point OIDN_BIN to the existing absolute oidnDenoise path}"
export WIDTH=640 PCT=100 DST=raw FR=220:476 SAMP=2
run_blender_step "$FILE" render.py > render.log 2>&1
python3 finish.py > finish.log 2>&1
cat video.json
