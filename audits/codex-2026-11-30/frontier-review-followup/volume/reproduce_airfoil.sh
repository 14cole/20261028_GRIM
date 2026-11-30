#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Remeasure initial DOF-budget refusals whose original log did not include a timer.
for spec in '5 3 6 5' '15 3 4 3'; do
    set -- $spec
    tag="results/airfoil$1-p$2-a$3-d$4-preflight-replay"
    python budget_job.py "$tag" inputs/airfoil.geo "$1" "$2" "$3" "$4" "$tag" --inches --selective --start -90 --step 1 --max-dofs 175000
done
# The first a5-d1 attempt was refused by the 325,000-DOF preflight.
tag=results/airfoil15-p3-a5-d1-retry
python budget_job.py "$tag" inputs/airfoil.geo 15 3 5 1 "$tag" --inches --selective --start -90 --step 1 --max-dofs 325000
for spec in '5 3 4 3 175000' '5 3 6 5 325000' '15 3 4 3 325000' '5 4 6 5 325000' '15 3 5 1 425000'; do
    set -- $spec
    tag="results/airfoil$1-p$2-a$3-d$4"
    [ "$5" = 325000 ] && tag="$tag-retry"
    [ "$5" = 425000 ] && tag="$tag-extended"
    python budget_job.py "$tag" inputs/airfoil.geo "$1" "$2" "$3" "$4" "$tag" --inches --selective --start -90 --step 1 --max-dofs "$5"
done
tag=results/airfoil15-p3-a5-d1-6g
FEM_PILOT_RSS_GIB=6 python budget_job.py "$tag" inputs/airfoil.geo 15 3 5 1 "$tag" --inches --selective --start -90 --step 1 --max-dofs 425000
python score.py
