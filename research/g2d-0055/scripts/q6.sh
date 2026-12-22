cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=4; rm -f tight.jsonl
one(){ l=$(GHOST_ROOT=$PWD/$1 timeout 1500 ./venv/bin/python auto.py $2 $3 $4 automatic 4 2>q6.err | tail -1); case "$l" in {*) echo "{\"rep\":$5,\"key\":\"$2:$3:$4\",${l#\{}";; *) echo "{\"rep\":$5,\"key\":\"$2:$3:$4\",\"arm\":\"$1\",\"fail\":\"$(tail -1 q6.err | tr -d '"\\' | cut -c1-160)\"}";; esac; }
for i in 1 2 3; do for c in "insert 16 2.5" "whorl 17 2.5" "strips 22 4" "foil 14 1"; do [ $((i%2)) = 1 ] && o="tight trial2" || o="trial2 tight"; for a in $o; do one $a $c $i >> tight.jsonl; done; done; done
export OPENBLAS_NUM_THREADS=1
(bash aud.sh trial2 0 insert:12:2 & bash aud.sh trial2 1 nestle:5.5:1.5 & bash aud.sh trial2 2 whorl:12:2 & wait) > aud3.txt
