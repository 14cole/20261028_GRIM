# final candidate against stock: exclusive coefficient split, ranks, storage, refinement; four pinned lanes, 1 thread each
cd "$(dirname "$0")"; while pgrep -f q8.sh >/dev/null; do sleep 5; done; rm -f split3.jsonl
g(){ core=$1; shift; for c in "$@"; do for a in base trial2; do SPLIT=1 OPENBLAS_NUM_THREADS=1 GHOST_ROOT=$PWD/$a taskset -c $core timeout 900 ./venv/bin/python sum.py compressed $c:1 2>>q9.err | tail -1 >> split3.jsonl; done; done; }
g 0 nestle:5.5:1.5 strips:16:3 & g 1 insert:12:2 ember:6:1.5 & g 2 foil:9.6:1 whorl:12:2 & g 3 notch:13.5:3 magnet:13:3 & wait; g 0 loose:10:2
