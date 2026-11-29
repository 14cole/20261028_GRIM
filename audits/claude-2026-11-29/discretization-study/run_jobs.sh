#!/bin/bash
# Complete jobs, one fresh process at a time.  GRIM_ROOT=<0ebf027> bash run_jobs.sh
mkdir -p results/jobs
for ghz in 2.5 15; do
 for spec in automatic:1e-3 dense:1e-3 compressed:1e-3 ghost_ladder:1e-3 hp_ladder:1e-3 nystrom:1e-3 nystrom_repair:1e-3 fem:1e-3 ghost_ladder:1e-4 hp_ladder:1e-4 nystrom:1e-4 nystrom_repair:1e-4; do
  m=${spec%%:*}; t=${spec##*:}; p=results/jobs/${m}_wedge_${ghz}_${t}
  [ -f $p.json ] && continue
  timeout 2400 python3 job.py $m wedge $ghz $t $p > $p.log 2>&1 || echo "{\"method\":\"$m\",\"ghz\":$ghz,\"target\":$t,\"failed\":\"exit $?\"}" > $p.failed
  tail -1 $p.log
 done
done
