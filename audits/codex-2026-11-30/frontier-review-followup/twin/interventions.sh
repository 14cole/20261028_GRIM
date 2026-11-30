#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export GRIM_ROOT="${GRIM_ROOT:-$PWD/../main}"
export SURVEY="${SURVEY:-$PWD/../claude/audits/claude-2026-11-30/frontier-review}"
which_py="${RESEARCH_PYTHON:-python}"
for level in coarse fine; do
    mkdir -p "results/$level"
    "$which_py" "$SURVEY/tree.py" "results/$level/host.json" "$which_py" replay.py "$level"
done
for line in "project --align" "gap2 --cap 2" "gap1 --cap 1" "gap05 --cap .5" "project-gap2 --align --cap 2" "project-gap1 --align --cap 1" "project-gap05 --align --cap .5"; do
    set -- $line
    mkdir -p "results/$1"
    "$which_py" "$SURVEY/tree.py" "results/$1/host.json" "$which_py" twin.py "$@" --literal results/fine/input.geo
done
mkdir -p results/explicit-fine
"$which_py" "$SURVEY/tree.py" results/explicit-fine/host.json "$which_py" twin.py explicit-fine --literal results/fine/input.geo
