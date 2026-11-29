#!/bin/bash
set -eu
repo=${1:?provide GHOST checkout}
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for rpt in 0 1; do
  routes="dense compressed"
  if [ "$rpt" = 1 ]; then routes="compressed dense"; fi
  for route in $routes; do
    for case_name in asymmetric near_gap; do
      if [ -f "matched/${case_name}_${route}_${rpt}/record.json" ] && python -c 'import json,sys;sys.exit(not json.load(open(sys.argv[1]))["all_targets_met"])' "matched/${case_name}_${route}_${rpt}/record.json"; then continue; fi
      taskset -c "${CPU:-4}" python matched.py "$repo" "$case_name" "$route" "$rpt"
    done
  done
done
