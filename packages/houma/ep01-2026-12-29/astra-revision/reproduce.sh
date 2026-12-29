#!/bin/bash
# Run only in a fresh sibling directory inside the private production workspace.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
test -d ../scene01/original
test -d ../day-qa/source
test -f ../day-scenes/output/S03-dry.wav
mkdir -p corrections frames
for f in original art timing.json;do if ! test -e "$f"; then ln -s "../scene01/$f" .;fi;done
if ! test -e master.mp4;then ln -s ../CORRECTED/master/HOUMA-EP01-THE-INVITATION-V3-ACTION-REVISED-PRIVATE.mp4 master.mp4;fi
if ! test -e prior.mp4;then ln -s ../CORRECTED/master/HOUMA-EP01-THE-INVITATION-ACTION-REVISED-REVIEW.mp4 prior.mp4;fi
echo "ffdf64a7064e77a3af4f0e9be69e75087ceb15a95d088b033b01ce37354e981a  master.mp4" |sha256sum -c -
echo "cf7a3cc73ac8fd18dbb79d510e37c9c2c29767f4e5ed2a9abd6f9583b92dfe06  prior.mp4" |sha256sum -c -
python build.py
python daybuild.py
if test "${1:-all}" = check;then
 python look.py recheck 11.33 21.08 22.7 23.5 31.5 33.16 34.75 63.7 82.6 83.2 83.6 94
 python daytest.py > test-results.txt
 exit
fi
for list in "0:120 120:228 228:306 306:380" "380:458 458:628 628:805" "805:978 978:1140";do
 pids=()
 for range in $list;do python morning.py "${range%:*}" "${range#*:}" >"log-${range%:*}.txt" & pids+=($!);done
 for pid in "${pids[@]}";do wait "$pid";done
done
bash day.sh
bash conform.sh
python comparison.py
bash finish.sh
