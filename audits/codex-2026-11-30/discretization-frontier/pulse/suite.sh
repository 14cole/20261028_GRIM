#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PYTHON=${PYTHON:-python}
for job in 'square 1' 'square 5' 'square mode' 'L 5' 'L 15'; do
    for rule in uniform graded; do
        for n in 8 16 32 64 128; do
            $PYTHON run.py $job "$n" "$rule"
        done
    done
done
for job in 'square mode' 'L 15'; do
    $PYTHON run.py $job 64 graded --quad 10 --suffix=-q10
done
