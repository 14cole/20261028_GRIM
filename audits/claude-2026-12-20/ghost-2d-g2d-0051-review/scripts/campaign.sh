#!/bin/bash
# Captures, full-row dense audits, then interleaved timing pairs. Two pinned lanes.
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; T=$1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
one() { python3 -B $S/s/one.py $T $S/s "$@" $S/k 2>>$O/err.log | tail -1; }
SMALL="star mix skew2k backed2 jitter2k coarse coarsediel"
LARGE="saw2k star10k mix9k skew12k jitter6k"
lane() { cpu=$1; shift; for c in "$@"; do for arm in base radial; do taskset -c $cpu bash -c "$(declare -f one); S=$S T=$T O=$O; one $c capture 0 $O $arm" >> $O/capture.jsonl; done; done; }
lane 0 star skew2k jitter2k coarsediel saw2k mix9k jitter6k & lane 2 mix backed2 coarse star10k skew12k & wait
for c in $SMALL saw2k mix9k skew12k jitter6k; do
  OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 python3 -B $S/s/one.py $T $S/s $c direct 0 $O base $S/k 2>>$O/err.log | tail -1 >> $O/direct.jsonl
done
rm -f $O/x-*.npy
timing() { cpu=$1; reps=$2; shift 2; for r in $(seq $reps); do for c in "$@"; do
  if [ $((r % 2)) = 1 ]; then order="base radial"; else order="radial base"; fi
  for arm in $order; do taskset -c $cpu bash -c "$(declare -f one); S=$S T=$T O=$O; one $c time $r $O $arm" >> $O/time.jsonl; done; done; done; }
timing 0 3 star skew2k jitter2k coarsediel & timing 2 3 mix backed2 coarse & wait
timing 0 2 saw2k mix9k jitter6k & timing 2 2 star10k skew12k & wait
echo done > $O/campaign.done
