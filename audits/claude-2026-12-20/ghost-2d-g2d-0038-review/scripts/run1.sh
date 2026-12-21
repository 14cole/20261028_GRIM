# usage: run1.sh NAME JSON
cd $S/r40/kit && source src/env.sh $S/r38/t/base >/dev/null 2>&1; cd $S/r47
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python3 -B s/g.py $S/r38/t/base $S/r47/s o/g-$1.npy "$2" > o/g-$1.json 2> o/g-$1.err
