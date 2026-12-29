set -eu
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python daybuild.py
python -c "import morning;morning.prop('backpack').save('day/carry.png')"
for job in '2 0 524' '2 524 1048' '2 1048 1572' '2 1572 2098' '3 0 728';do
 set -- $job
 python dayrender.py "$@" > day/log$1-$2.txt 2>&1 &
done
wait
test "$(ls day/*.json|wc -l)" = 5
