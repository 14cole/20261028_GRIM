# the finely oversampled dielectric circle (12,800 unknowns) in stock and candidate; reciprocity in both arms
cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=1
r(){ GHOST_ROOT=$PWD/$1 timeout 1500 ./venv/bin/python "${@:3}" 2>&1 | grep -v "^ " | tail -5 > w-$2; }
r base dielbase why.py diel 3200 & r trial2 dielnest why.py diel 3200 & 
(for a in base trial2; do r $a recip-insert-$a phys.py recip insert 3.5; r $a recip-whorl-$a phys.py recip whorl 3.5; done) & 
r trial2 diel2400 why.py diel 2000,2400 & wait
