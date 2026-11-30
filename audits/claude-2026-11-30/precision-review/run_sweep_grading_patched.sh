#!/bin/bash
# Repeat, on the tree with the first-order quadrature repair, every grading case that never returned on 0ebf027.
# GRIM_ROOT=<0ebf027 + candidate.patch> bash run_sweep_grading_patched.sh  -> results/sweep_grading_patched.jsonl  (resumable)
out=results/sweep_grading_patched.jsonl; touch $out
python3 -c "
import json
for l in open('results/sweep_grading.jsonl'):
    r=json.loads(l)
    if 'no_result' in r: print(r['fixture'],r['ratio'],r['layers'])" | while read f r L; do
  lim=120; [ $f = mixed15 ] && lim=420
  grep -q "\"fixture\": \"$f\", \"ratio\": $r, \"layers\": $L[,}]" $out && continue
  timeout $lim python3 sweep_grading.py $f $r $L $out > /dev/null 2> results/sweep_grading.err || echo "{\"fixture\": \"$f\", \"ratio\": $r, \"layers\": $L, \"no_result\": \"exit $? within $lim s (124 = never returned)\"}" >> $out
done
