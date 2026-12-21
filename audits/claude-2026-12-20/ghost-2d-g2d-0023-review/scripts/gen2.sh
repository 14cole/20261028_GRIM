cd $S/r40/kit; export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
Q=$S/r38/t/q; X=$S/r40/t/x; W=$S/r40/gw
v(){ t=$1; shift; G=$t PYTHONPATH=$t:$S/r40/kit/src python3 -B src/version.py "$@" >> $S/r40/gw/log.txt 2>&1 || echo "FAIL $*" >> $S/r40/gw/log.txt; }
v2(){ t=$1; shift; G=$t PYTHONPATH=$t:$PWD/src python3 -B src/version2.py "$@" >> $W/log.txt 2>&1 || echo "FAIL $*" >> $W/log.txt; }
v $Q vguidedbase $W 1 27 auto 0 1 101 &
v $X vguidedfix $W 1 27 auto 0 1 101 &
v $X s777w27fix $W 1 27 auto 0 1 777 &
v $X s777w256fix $W 1 256 auto 0 1 777 &
wait
v $Q s777w27base $W 2 27 auto 0 1 777 &
v $Q s777w256base $W 2 256 auto 0 1 777 &
wait
SECOND=1 v2 $X twicefix $W 4 27 auto 10
v $X v14fix $W 4 27 auto 14
v $X v1fix $W 4 27 auto 1
v $X w256t1fix $W 4 256 auto 1
v $X w256t2fix $W 4 256 auto 2
echo GEN2_DONE >> $W/log.txt
