# nine far-cost checks, three alternating pairs, 1 thread each, four pinned lanes: the method of the 0055 stop rule
cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=1 SPLIT=1
g(){ core=$1; shift; for i in 1 2 3; do for c in "$@"; do [ $((i%2)) = 1 ] && o="base rev" || o="rev base"
for a in $o; do l=$(GHOST_ROOT=$PWD/$a taskset -c $core timeout 900 ./venv/bin/python sum.py compressed $c:1 2>>far9.err | tail -1); echo "{\"rep\":$i,${l#\{}" >> far9.jsonl; done; done; done; }
g 0 nestle:5.5:1.5 strips:16:3 & g 1 insert:12:2 ember:6:1.5 & g 2 foil:9.6:1 whorl:12:2 & g 3 notch:13.5:3 magnet:13:3 loose:10:2 & wait
