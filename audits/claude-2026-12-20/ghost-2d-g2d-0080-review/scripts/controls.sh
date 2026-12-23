#!/bin/bash
# Clean controls: FMM compact, four threads, then stock dense with an all-row audit of every delivered batch.
. "$(dirname "$0")/common.sh"
for c in notch gap wedge80 pebbles twins80 skew400 test_duet_20 widemagnet_7_6 wideprism_12_12 p3_insert; do
  run 4 clean.jsonl -- $c fmm clean
  run 4 clean.jsonl INJECT=near STAGE=factor MAG=1e-3 SEED=1 ROW=u -- $c fmm near3
  run 4 clean.jsonl INJECT=near STAGE=factor MAG=1e-6 SEED=1 ROW=u -- $c fmm near6
  run 4 clean-direct.jsonl -- $c direct dense
  rm -f $O/x-$c-*.npy
done
for c in ramp strips bridge; do run 4 sheets.jsonl -- $c fmm clean; done
echo done > $O/controls.done
