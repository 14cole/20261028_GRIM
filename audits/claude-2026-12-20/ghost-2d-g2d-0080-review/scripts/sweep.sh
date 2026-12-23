#!/bin/bash
# Seeded fault sweep on one case: three single-thread lanes per group, then a stock dense all-row audit of the group.
# usage: sweep.sh CASE GROUP...
. "$(dirname "$0")/common.sh"
c=$1; shift
one() { local line="$1"; local envs=${line%% -- *}; local rest=${line##* -- }
  env $envs THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python3 -B $S/s/fmm1.py $M $F $CH $rest $O 2>>$O/err.log | tail -1 >> $O/sweep-$c-$G.jsonl; }
export -f one; export S O M F CH c
for G in "$@"; do export G
  python3 $S/s/jobs.py $c $G | xargs -d '\n' -P 3 -I{} bash -c 'one "$@"' _ {}
  run 4 sweep-$c-$G-direct.jsonl -- $c direct dense
  rm -f $O/x-$c-*.npy
done
echo done > $O/sweep-$c.done
