cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=4; rm -f ctl.jsonl
# one timed run, then its field error against the dense reference
one(){ l=$(GHOST_ROOT=$PWD/$1 timeout 1500 ./venv/bin/python auto.py $2 $3 $4 automatic 4 2>err-ctl-$1-$2.txt | tail -1); case "$l" in {*) ;; *) l='{"arm":"'$1'","fail":true}';; esac
e=$(./venv/bin/python -c "
import numpy as np,json
F,G=np.load('X-automatic1-$1-$2.npy'),np.load('D-$2-$3.0-$4.npy');print(json.dumps([float('%.2g'%x) for x in abs(F-G).max(0)/abs(G).max(0)]))")
echo "{\"rep\":$5,\"key\":\"$2:$3:$4\",\"field\":$e,${l#\{}"; }
for i in 1 2 3; do for c in "insert 16 2.5" "nestle 11 2.5"; do o="base cut third trial2"; [ $i = 2 ] && o="trial2 third cut base"; [ $i = 3 ] && o="cut base trial2 third"
for a in $o; do one $a $c $i >> ctl.jsonl; done; done; done
