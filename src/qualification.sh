#!/usr/bin/env bash
# Untimed. Allow independent checks to finish if another one fails.
set -eu
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
export PYTHONPATH="$BASE:$PWD/src" G="$BASE"
test ! -e bench/suite.txt
(
 cd "$B"
 G="$B" PYTHONPATH="$B" "$P" -B -m unittest discover -s tests
) >bench/suite.txt 2>&1 &
suite=$!
(
 for f in 1 2 3 4;do "$P" -B src/air_reference.py "$f";done
) >"$R/lu.log" 2>&1 &
dense=$!
(
 G="$B" PYTHONPATH="$B:$PWD/src" "$P" -B src/series.py
 G="$B" "$P" -IB src/test_width.py -v >bench/width.txt 2>&1
 G="$B" "$P" -IB src/floor_test.py >bench/floor.txt
) >"$R/physics.log" 2>&1 &
phys=$!
error=0
wait "$dense" || error=1
wait "$phys" || error=1
for c in coat pair magnet generous;do
 CANDIDATE="$B" "$P" -B src/replay.py "$c" >"$R/$c.log" 2>&1 || error=1
done
wait "$suite" || error=1
exit "$error"
