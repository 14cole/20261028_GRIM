# both arms side by side on two lanes, so they share the same load
cd "$(dirname "$0")"; export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
for g in 4 6 8 10; do for a in stock shared; do timeout 1200 ../venv/bin/python tr.py $a airfoil $g t2 > t2-$a-foil$g.txt 2>&1 & done; wait; done
