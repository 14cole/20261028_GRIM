cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=4 TH=4 GHOST_ROOT=$PWD/base; for c in "sliver 4.2 2.0" "onion 5.2 2.0" "comb 11.5 3.0" "disc 4.1 2.0"; do timeout 1500 ./venv/bin/python ref.py $c 2>&1 | tail -1; done > refs.txt
for a in base rev; do GHOST_ROOT=$PWD/$a OPENBLAS_NUM_THREADS=1 timeout 1500 ./venv/bin/python power.py notch comb whorl 2>&1 | grep '^{' > power-$a.txt & done; wait
