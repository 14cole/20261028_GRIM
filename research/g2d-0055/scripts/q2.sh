cd "$(dirname "$0")"; while pgrep -f lane.sh >/dev/null; do sleep 3; done
export OPENBLAS_NUM_THREADS=4
one(){ l=$(GHOST_ROOT=$PWD/$1 timeout 900 ./venv/bin/python auto.py $2 $3 $4 automatic 4 2>q2.err | tail -1); case "$l" in {*) echo "{\"rep\":$5,\"key\":\"$2:$3:$4\",${l#\{}";; *) echo "{\"rep\":$5,\"key\":\"$2:$3:$4\",\"arm\":\"$1\",\"fail\":\"$(tail -1 q2.err | tr -d '"\\' | cut -c1-160)\"}";; esac; }
rm -f auto2.jsonl auto3.jsonl
for i in 1 2 3; do for c in "insert 16 2.5" "loose 14 2.5" "strips 22 4" "foil 14 1" "whorl 17 2.5" "ember 8.2 2"; do [ $((i%2)) = 1 ] && o="base trial" || o="trial base"; for a in $o; do one $a $c $i >> auto2.jsonl; done; done; done
for c in "magnet 9.5 2" "loose 10 2" "strips 16 3" "foil 9.6 1" "whorl 12 2" "ember 6 1.5"; do one base $c 1 >> auto3.jsonl; done
GHOST_ROOT=$PWD/base TH=4 timeout 3000 ./venv/bin/python ref.py nestle 11 2.5 2>&1 | tail -2 > ref19.log
