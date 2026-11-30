#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for geom in held twin; do
    if [ "$geom" = held ]; then tag=held-star; f=4.347601665727379; else tag=twin; f=5; fi
    for level in '3 4 3' '4 8 8' '4 12 10'; do
        set -- $level
        python solve.py "inputs/$geom.geo" "$f" "$1" "$2" "$3" "results/$tag-local-p$1-a$2-d$3" --gap-check
    done
    python solve.py "inputs/$geom.geo" "$f" 4 10 10 "results/$tag-exterior-control" --radius-factor 1.19 --extra-modes 24
done
for pair in 'square 5.29963200000958' 'squaredetuned 5.300161963209581'; do
    set -- $pair; tag=$1; f=$2
    for level in '3 6 5' '4 8 8' '4 12 10'; do
        set -- $level
        python solve.py inputs/square.geo "$f" "$1" "$2" "$3" "results/$tag-p$1-a$2-d$3"
    done
done
python controls.py
python solve.py inputs/transparent.geo 4.347601665727379 4 8 2 results/transparent --extra-modes 20
python solve.py inputs/transparent.geo 4.347601665727379 4 14 3 results/transparent-fine --extra-modes 22
for sides in 32 64 128; do
    python solve.py "inputs/cylinder$sides.geo" 5 4 8 0 "results/cylinder$sides" --extra-modes 20
done
