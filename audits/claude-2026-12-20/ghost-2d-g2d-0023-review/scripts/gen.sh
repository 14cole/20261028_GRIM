cd $S/r40/kit; export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
Q=$S/r38/t/q; X=$S/r40/t/x; W=$S/r40/gw
v(){ t=$1; shift; G=$t PYTHONPATH=$t:$S/r40/kit/src python3 -B src/version.py "$@" >> $S/r40/gw/log.txt 2>&1 || echo "FAIL $*" >> $S/r40/gw/log.txt; }
v $Q vcontrol $W 4 128 lu
for i in 0 10 2; do v $Q v${i}base $W 4 27 auto $i; v $X v${i}fix $W 4 27 auto $i; done
v $Q voff $W 1 27 off
echo GEN1_DONE >> $S/r40/gw/log.txt
