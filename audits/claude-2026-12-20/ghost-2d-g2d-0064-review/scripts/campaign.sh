#!/bin/bash
# G2D-0064 audit campaign. Arms: stock (pinned main), old (frozen 0061), new (0063 candidate), acc / ram (accuracy-only and
# memory-only builds), chk (candidate with the checked tile variant). R suffix = forced fit refusal (tile fallback).
S=$(cd "$(dirname "$0")/.." && pwd); O=$S/o; W=$S/w
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 FORCE=1
tree() { case $1 in stock) echo $W/tools/GHOST;; old) echo $W/frozen;; new*) echo $W/final/candidate;; acc) echo $W/final/accuracy;; ram) echo $W/final/memory;; chk*) echo $W/checked;; esac; }
# run CPU CASE MODE REP LABEL FILE
run() { n=1; [ $5 = stock ] && n=; NEAR=$n taskset -c $1 python3 -B $S/s/one.py $(tree $5) $S/s $2 $3 $4 $O $5 $W/base/native 2>>$O/err.log | tail -1 >> $O/$6; }
direct() { OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 NEAR= taskset -c 0-3 python3 -B $S/s/one.py $W/tools/GHOST $S/s $1 direct 0 $O stock $W/base/native 2>>$O/err.log | tail -1 >> $O/direct.jsonl; rm -f $O/x-$1-*.npy; }
par() { i=0; for job in "$@"; do eval "$job" & i=$((i+1)); [ $((i%4)) = 0 ] && wait; done; wait; }
for c in skew400 lobes250 tri3 duo ring400; do
  par "run 0 $c capture 0 stock capture.jsonl" "run 1 $c capture 0 old capture.jsonl" "run 2 $c capture 0 new capture.jsonl" "run 3 $c capture 0 acc capture.jsonl" \
      "run 0 $c capture 0 ram capture.jsonl" "run 1 $c capture 0 chk capture.jsonl" "INJECT=reject run 2 $c capture 0 newR capture.jsonl" "INJECT=reject run 3 $c capture 0 chkR capture.jsonl"
  for r in 1 2 3 4; do par "FITSEED=1 run 0 $c capture $r old capture.jsonl" "FITSEED=1 run 1 $c capture $r new capture.jsonl" "FITSEED=1 run 2 $c capture $r stock capture.jsonl"; done
  direct $c
done
for c in weak lossy pecnear solo lossy.p2 weak.p3 lobes250.p2; do
  par "run 0 $c capture 0 stock capture.jsonl" "run 1 $c capture 0 old capture.jsonl" "run 2 $c capture 0 new capture.jsonl" "run 3 $c capture 0 ram capture.jsonl"
  direct $c
done
echo part1 > $O/part1.done
# injections on the candidate (and the checked variant where the tile path matters)
for k in cancel memory perturb badfix nanfix tear; do INJECT=$k run 0 skew400 time 0 new inject.jsonl; done
for k in reject tear badfix; do AUTO=dense INJECT=$k run 0 skew400 time 0 new inject.jsonl; AUTO=none INJECT=$k run 0 skew400 time 0 new inject.jsonl; done
for k in reject tear; do AUTO=none INJECT=$k run 0 skew400 time 0 chk inject.jsonl; done
INJECT=perturb run 0 tri3 capture 9 new capture2.jsonl; INJECT=perturb run 0 skew400 capture 9 new capture2.jsonl
for c in tri3 skew400; do OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 NEAR= taskset -c 0-3 python3 -B $S/s/one.py $W/tools/GHOST $S/s $c direct 0 $O stock $W/base/native 2>>$O/err.log | tail -1 >> $O/direct2.jsonl; rm -f $O/x-$c-*.npy; done
for c in skew400 tri3; do THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 run 0-3 $c time 0 new threads.jsonl; run 0 $c time 0 new threads.jsonl; done
echo part2 > $O/part2.done
# large
for c in skew400big skew12k; do par "run 0 $c capture 0 stock capture.jsonl" "run 1 $c capture 0 old capture.jsonl" "run 2 $c capture 0 new capture.jsonl"; direct $c; done
echo part3 > $O/part3.done
# quiet timing: one lane, rotated triples
for r in 1 2 3; do for c in skew400 lobes250 tri3 duo ring400; do
  case $r in 1) order="stock old new";; 2) order="new stock old";; 3) order="old new stock";; esac
  for a in $order; do run 1 $c time $r $a time.jsonl; done; done; done
for r in 1 2; do for c in skew400big skew12k; do case $r in 1) order="old new";; 2) order="new old";; esac; for a in $order; do run 1 $c time $r $a time.jsonl; done; done; done
echo done > $O/campaign.done
