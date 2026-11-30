#!/bin/bash
# GRIM_ROOT=<0ebf027> bash run_sweep_grading.sh   -> results/sweep_grading.jsonl  (resumable)
out=results/sweep_grading.jsonl; touch $out
for f in gap junction coated_tri notch mixed15; do
 lim=120; [ $f = mixed15 ] && lim=420
 for r in 0.5 0.3 0.7; do for L in 0 1 2 3 4 6 8 12 16; do
  [ $L = 0 ] && [ $r != 0.5 ] && continue
  grep -q "\"fixture\": \"$f\", \"ratio\": $r, \"layers\": $L[,}]" $out && continue
  timeout $lim python3 sweep_grading.py $f $r $L $out > /dev/null 2> results/sweep_grading.err || echo "{\"fixture\": \"$f\", \"ratio\": $r, \"layers\": $L, \"no_result\": \"exit $? within $lim s (124 = never returned)\", \"err\": $(tail -1 results/sweep_grading.err | python3 -c 'import json,sys;print(json.dumps(sys.stdin.read()[:200]))')}" >> $out
 done; done
done
