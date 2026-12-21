cd $S/r43; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
R="python3 -B s/census.py $S/r38/t/base $S/r40/kit/src $S/r43/o"
SEED=20261221 FREQ=6 CENSUS=1 STOP=1 timeout 900 $R F6 > o/F6.log 2>&1
SEED=20261221 FREQ=10 CENSUS=1 STOP=1 timeout 1500 $R F10 > o/F10.log 2>&1
SEED=20261221 CASE=kite3 FREQ=8 FACT=compressed CENSUS=1 STOP=1 timeout 900 $R K8 > o/K8.log 2>&1
SEED=1108550776434041670 REPAIR=0 timeout 1200 $R N8 > o/N8.log 2>&1
echo chain-finished > o/chain.done
