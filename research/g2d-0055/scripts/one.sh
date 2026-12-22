cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=1
if [ $1 = ref ]; then GHOST_ROOT=$PWD/base timeout 300 ./venv/bin/python ref.py $2 $3 $4 2>&1 | tail -1
else GHOST_ROOT=$PWD/$1 timeout 300 ./venv/bin/python sum.py compressed $2:$3:${4:-1.0} > pan-$1-$2:$3.txt 2>&1; echo "$1 $2 exit $?"; fi
