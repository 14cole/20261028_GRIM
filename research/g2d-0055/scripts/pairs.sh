# pairs.sh OUT THREADS REPEATS case...   alternating fresh processes, one at a time
cd "$(dirname "$0")"; out=$1; th=$2; rep=$3; shift 3
for i in $(seq $rep); do for c in "$@"; do
  [ $((i%2)) = 1 ] && o="base trial" || o="trial base"
  for a in $o; do l=$(GHOST_ROOT=$PWD/$a OPENBLAS_NUM_THREADS=$th timeout 900 ./venv/bin/python sum.py compressed $c:$th 2>pairs.err | tail -1)
    case "$l" in {*) echo "{\"rep\":$i,\"key\":\"$c\",${l#\{}" >> $out;; *) echo "{\"rep\":$i,\"key\":\"$c\",\"arm\":\"$a\",\"fail\":\"$(tail -1 pairs.err | tr -d '"\\' | cut -c1-160)\"}" >> $out;; esac
  done; done; done
