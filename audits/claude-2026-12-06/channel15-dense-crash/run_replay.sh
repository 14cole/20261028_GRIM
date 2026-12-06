#!/bin/bash
# Whole-request replay witness on current main b541b71: patched (ov_replay) first, then stock. One at a time.
# usage: S=<scratch with mainb5 and ov_replay> ./run_replay.sh
A=$(cd "$(dirname "$0")" && pwd)
for v in ov_replay mainb5; do
  mkdir -p $S/ch15/auto_$v && cd $S/ch15/auto_$v && \
  python $A/launch.py $S/ch15/auto_$v/auto python $A/inner.py $S/$v $A/results/case.geo 15 $S/ch15/auto_$v/auto --budget 13 --mode automatic --dump-every 0
done
