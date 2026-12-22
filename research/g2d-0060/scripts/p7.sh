# p7.sh OUT ARM-A ARM-B "case scale freq"...   three alternating fresh pairs, Automatic, 4 threads, one process at a time
cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=4; out=$1 A=$2 B=$3; shift 3
for i in 1 2 3; do for c in "$@"; do set -- $c; [ $((i%2)) = 1 ] && o="$A $B" || o="$B $A"
for a in $o; do l=$(GHOST_ROOT=$PWD/$a timeout 1500 ./venv/bin/python auto.py $c automatic 4 2>$out.err | tail -1)
case "$l" in {*) echo "{\"rep\":$i,\"key\":\"$1:$2:$3\",${l#\{}";; *) echo "{\"rep\":$i,\"key\":\"$1:$2:$3\",\"arm\":\"$a\",\"fail\":\"$(tail -1 $out.err | tr -d '"\\' | cut -c1-160)\"}";; esac >> $out; done; done; done
