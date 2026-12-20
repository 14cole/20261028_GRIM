#!/bin/bash
# usage: plans.sh OUTDIR   plan-only probes: nine cases x CPU grants x (base, draft #79)
R=$(cd "$(dirname "$0")/.." && pwd); . $R/s/cases.sh; O=$1; mkdir -p $O; export PYTHONDONTWRITEBYTECODE=1
for g in "all:0:c4p4" "0-2:0:c3p3" "0-1:0:c2p2" "0:0:c1p1" "all:2:c4p2emu" "0-1:1:c2p1emu" "0-2:2:c3p2emu"; do IFS=: read cpus phys name <<< "$g"
 for c in pair-tail trap-tail blob-tail foil-tail control pair trap blob foil; do for t in base p79; do
  tag=$c.$name.$t; [ -s $O/$tag.json ] && continue
  extra=""; [ $phys != 0 ] && extra="phys=$phys"
  if [ $cpus = all ]; then python3 $R/s/fsw.py $R/t/$t $tag $O ${CASE[$c]} plan=1 $extra > $O/$tag.log 2>&1
  else taskset -c $cpus python3 $R/s/fsw.py $R/t/$t $tag $O ${CASE[$c]} plan=1 $extra > $O/$tag.log 2>&1; fi
 done; done; done; echo done > $O/plans.done
