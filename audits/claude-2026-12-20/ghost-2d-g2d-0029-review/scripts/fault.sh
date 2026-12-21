cd $S/r43; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
R="python3 -B s/census.py $S/r38/t/base $S/r40/kit/src $S/r43/o"
export CASE=kite3 FREQ=8 FACT=compressed SEED=20261221 REPAIR=1 EXTRA=11,22,33 CAP=4000000
timeout 600 $R D0 > o/D0.log 2>&1
DAMAGE=5:0:5e-11 timeout 600 $R D1 > o/D1.log 2>&1
DAMAGE=5:0:5e-11,40:0:5e-11 timeout 600 $R D2 > o/D2.log 2>&1
DAMAGE=5:0:3e-11,5:1:3e-11 timeout 600 $R D3 > o/D3.log 2>&1
DAMAGE=5:0:5e-11 TIGHT=100000 timeout 600 $R D1T > o/D1T.log 2>&1
DAMAGE=5:0:5e-11 CAP=1000 timeout 600 $R D1C > o/D1C.log 2>&1
DAMAGE=5:0:5e-11 CENSUS=1 STOP=0 timeout 600 $R D1X > o/D1X.log 2>&1
echo ok > o/fault.done
