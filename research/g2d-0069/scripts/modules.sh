# regression modules, four lanes
cd "$(dirname "$0")/k69"; mkdir -p tests69; export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 GHOST_2D_MIRROR_LU=0
for a in stockx sharedx; do for t in $(cat ../mods.txt); do echo "$a $t"; done; done | xargs -P4 -L1 bash -c 'cd $0; timeout 1500 ../../venv/bin/python -m unittest tests.$1 > ../tests69/$0-$1.txt 2>&1; echo "$0 $1 rc=$? $(tail -3 ../tests69/$0-$1.txt | tr "\n" " ")" >> ../tests69/summary.txt'
