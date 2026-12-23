#!/bin/bash
# Second batch: large faults, the trial seal, replay and determinism, cancellation gaps, then a second-case sweep.
. "$(dirname "$0")/common.sh"
for m in 1 10 100; do for s in 1 2; do run 1 big.jsonl INJECT=near STAGE=factor ROW=u MAG=$m SEED=$s -- notch fmm nu$m.$s; done; done
for m in 1e-3 1; do run 1 big.jsonl INJECT=xout MAG=$m SEED=1 -- notch fmm xo$m; done
run 1 big.jsonl -- notch fmm clean
run 1 big.jsonl FREQS=1,1.07 -- notch fmm replay2;  run 1 big.jsonl FREQS=1.07 -- notch fmm single107
run 1 big.jsonl -- notch fmm rep1; run 4 big.jsonl -- notch fmm rep4; run 4 big.jsonl -- notch fmm rep4b
run 4 big-direct.jsonl -- notch direct dense; cp $O/f-notch-dense.npy $O/f-notch-dense-f1.npy
run 4 big-direct.jsonl FREQS=1,1.07 -- notch direct dense2
# trial seal: clean cost, detection, and whether the product then recovers
run 1 seal.jsonl PROTECT=1 -- notch fmm seal-clean
run 1 seal.jsonl PROTECT=1 INJECT=near STAGE=factor ROW=u MAG=1e-9 -- notch fmm seal-nu9
run 1 seal.jsonl PROTECT=1 INJECT=farrow STAGE=solve ROW=u MAG=1e-3 -- notch fmm seal-fr3
run 1 seal.jsonl PROTECT=1 AUTO=dense INJECT=near STAGE=factor ROW=u MAG=1e-3 -- notch fmm seal-auto-nu3
run 1 seal.jsonl PROTECT=linalg AUTO=dense INJECT=near STAGE=factor ROW=u MAG=1e-3 -- notch fmm seal-autoL-nu3
run 4 seal.jsonl PROTECT=1 -- wedge80 fmm seal-clean; run 4 seal.jsonl PROTECT=1 -- twins80 fmm seal-clean; run 4 seal.jsonl PROTECT=1 -- test_duet_20 fmm seal-clean
run 4 seal.jsonl CKLOG=1 -- test_duet_20 stock stock-ck
rm -f $O/x-*.npy
$S/s/sweep.sh p3_insert unsampled far other
echo done > $O/batch2.done
