cd $S/r46; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
SEED=777 FREQ=8 PAIR=12398 EXTRA=11,12,13,14 CENSUS=1 SAVE=1 timeout 3000 python3 -B s/census.py $S/r38/t/base $S/r40/kit/src $S/r46/o P8 > o/P8.log 2>&1
echo ok > o/pair.done
