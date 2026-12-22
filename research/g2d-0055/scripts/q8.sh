cd "$(dirname "$0")"; while pgrep -f q7.sh >/dev/null; do sleep 5; done
export OPENBLAS_NUM_THREADS=4 TH=4
for c in "strips 22 4" "foil 14 1" "whorl 17 2.5" "ember 8.2 2"; do GHOST_ROOT=$PWD/base timeout 1500 ./venv/bin/python ref.py $c 2>&1 | tail -1; done > ref13.txt
export OPENBLAS_NUM_THREADS=1
p(){ GHOST_ROOT=$PWD/trial2 timeout 1500 ./venv/bin/python "$@" 2>&1 | tail -4; }
(p phys.py pec 1600,3200 > ph1.txt & p phys.py diel 1600,3200 > ph2.txt & p phys.py recip insert 1 > ph3.txt; p phys.py recip whorl 1 > ph4.txt; wait)
for a in base trial2; do GHOST_ROOT=$PWD/$a timeout 1500 ./venv/bin/python power.py whorl thicket > pw-$a.txt 2>&1 & done; wait
