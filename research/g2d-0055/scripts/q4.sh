cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=4
for c in "insert 16 2.5" "loose 14 2.5" "nestle 11 2.5"; do GHOST_ROOT=$PWD/base TH=4 timeout 3000 ./venv/bin/python ref.py $c 2>&1 | tail -2 >> ref19.log; done
