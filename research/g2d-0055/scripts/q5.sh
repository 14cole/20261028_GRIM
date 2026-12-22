cd "$(dirname "$0")"; while pgrep -f "[f]e.py" >/dev/null; do sleep 3; done
export OPENBLAS_NUM_THREADS=1
(X_FIT=.1 GHOST_ROOT=$PWD/base ./venv/bin/python fes.py insert 16 2.5 2>&1 | tail -1 & GHOST_ROOT=$PWD/trial2 ./venv/bin/python fe.py insert 16 2.5 2>&1 | tail -1 & GHOST_ROOT=$PWD/base ./venv/bin/python fe.py insert 16 2.5 2>&1 | tail -1 & wait) > stocktight.txt
grep -E "^trial " jobs1.txt | sed 's/^trial/trial2/' | xargs -P4 -L1 bash one.sh > jobs2.log 2>&1
export OPENBLAS_NUM_THREADS=4; rm -f auto5.jsonl
one(){ l=$(GHOST_ROOT=$PWD/$1 timeout 900 ./venv/bin/python auto.py $2 $3 $4 automatic 4 2>q5.err | tail -1); case "$l" in {*) echo "{\"rep\":$5,\"key\":\"$2:$3:$4\",${l#\{}";; *) echo "{\"rep\":$5,\"key\":\"$2:$3:$4\",\"arm\":\"$1\",\"fail\":\"$(tail -1 q5.err | tr -d '"\\' | cut -c1-160)\"}";; esac; }
for i in 1 2 3; do for c in "insert 16 2.5" "loose 14 2.5" "strips 22 4" "foil 14 1" "whorl 17 2.5" "ember 8.2 2" "nestle 11 2.5"; do [ $((i%2)) = 1 ] && o="base trial2" || o="trial2 base"; for a in $o; do one $a $c $i >> auto5.jsonl; done; done; done
