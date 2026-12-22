#!/bin/bash
# G2D-0059 review campaign. Captures and all-row audits first (all cores), then timing on two pinned lanes.
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; T=$1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
run() { taskset -c $1 python3 -B $S/s/one.py $T $S/s $2 $3 $4 $O $5 $S/k 2>>$O/err.log | tail -1; }
ARMS="base radial stream joint"
direct() { OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 run 0-3 $1 direct 0 base >> $O/direct.jsonl; rm -f $O/x-$1-*.npy; }
export FORCE=1
cap() { cpu=$1; shift; for c in "$@"; do for a in $ARMS; do run $cpu $c capture 0 $a >> $O/capture.jsonl; done; done; }
cap 0 gap2 backed2 star & cap 1 dense17 jitter2k coarse & cap 2 fins saw2k coarsediel & cap 3 mix skew2k & wait
for c in gap2 dense17 fins mix backed2 jitter2k coarse coarsediel saw2k skew2k star; do direct $c; done
# the submitter's adverse case with three independent seed sets
for r in 0 1 2; do i=0; for a in $ARMS; do run $i pebbles capture $r $a >> $O/capture.jsonl & i=$((i+1)); done; wait; done
direct pebbles
# controls: second-order mesh, missing library, four threads
for a in base joint; do run 0 gap2.p2 time 0 $a >> $O/control.jsonl; done
NOLIB=1 run 0 gap2 time 0 stream >> $O/control.jsonl; run 0 gap2 time 0 base >> $O/control.jsonl; run 0 gap2 time 0 stream >> $O/control.jsonl
for c in gap2 fins; do THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 run 0-3 $c time 0 stream >> $O/control.jsonl; done
run 0 fins time 0 stream >> $O/control.jsonl
# large audits
i=0; for a in $ARMS; do run $i mix9k capture 0 $a >> $O/capture.jsonl & i=$((i+1)); done; wait; direct mix9k
i=0; for a in $ARMS; do run $i gap2big capture 0 $a >> $O/capture.jsonl & i=$((i+1)); done; wait; direct gap2big
echo audits > $O/audits.done
# timing: rotated quartets, two lanes
quartet() { cpu=$1; file=$2; reps=$3; shift 3; for r in $(seq 1 $reps); do for c in "$@"; do
  case $((r%4)) in 1) order="base radial stream joint";; 2) order="joint stream radial base";; 3) order="stream base joint radial";; 0) order="radial joint base stream";; esac
  for a in $order; do run $cpu $c time $r $a >> $O/$file; done; done; done; }
quartet 0 time-forced.jsonl 3 gap2 fins mix & quartet 2 time-forced.jsonl 3 dense17 backed2 jitter2k & wait
unset FORCE
quartet 0 time-auto.jsonl 3 gap2 fins mix & quartet 2 time-auto.jsonl 3 dense17 backed2 jitter2k & wait
quartet 0 time-large.jsonl 2 star10k jitter6k gap2big & quartet 2 time-large.jsonl 2 mix9k skew12k & wait
echo done > $O/campaign.done
