#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export GRIM_ROOT="${GRIM_ROOT:-$PWD/../main}"
export SURVEY="${SURVEY:-$PWD/../claude/audits/claude-2026-11-30/frontier-review}"
py="${RESEARCH_PYTHON:-python}"
for line in 'ref1 --ppw 13 --depth 9 --ratio .52 --cap 1.15' 'ref2 --ppw 20 --depth 12 --ratio .56 --cap .72' 'ref3 --ppw 26 --depth 14 --ratio .58 --cap .46' 'refp2 --degree 2 --ppw 28 --depth 13 --ratio .54 --cap .50'; do
    "$py" twin.py $line
done
sh interventions.sh
sh actual.sh
"$py" trace.py 6 8 7 8
"$py" trace.py 8 11 9 6
for kind in star gap01 gap002; do "$py" held_filter.py "$kind"; done
"$py" score.py
