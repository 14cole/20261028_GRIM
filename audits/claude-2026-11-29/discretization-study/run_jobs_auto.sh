#!/bin/bash
# Follow-up jobs, one fresh process at a time.  GRIM_ROOT=<0ebf027> bash run_jobs_auto.sh
mkdir -p results/jobs_auto
for case in wedge_2.5 wedge_15 mixed_x1_2.5 mixed_x1_15 mixed_x2_15; do
 big=dense; [ $case = mixed_x2_15 ] && big=compressed
 for m in auto_std_L0 auto_std_L4 auto_std_L8 auto_tight_L0 auto_tight_L8 auto_tight_L12 \
          graded_dense_1e-3 graded_dense_1e-4 graded_compressed_1e-4 uniform_${big}_1e-3 uniform_${big}_1e-4; do
  p=results/jobs_auto/${m}__${case}
  [ -f $p.json ] && continue
  timeout 3000 python3 job_auto.py $m $case $p > $p.log 2>&1 || echo "{\"method\":\"$m\",\"case\":\"$case\",\"failure\":\"exit $? (124 = 50 min limit, 137 = killed for memory)\"}" > $p.json
  tail -1 $p.log
 done
done
