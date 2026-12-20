#!/bin/bash
# usage: timed.sh LIST OUTDIR   one run at a time (timing runs must be alone on the host); each line: CPULIST TREE TAG CASE [extra key=value ...]
R=$(cd "$(dirname "$0")/.." && pwd); . $R/s/cases.sh; O=$2; mkdir -p $O; export PYTHONDONTWRITEBYTECODE=1
grep -v '^#' $1 | grep . | while read cpus tree tag case extra; do
  [ -s $O/$tag.json ] && continue
  python3 $R/s/fsm.py $cpus $R/t/$tree $tag $O ${CASE[$case]:-} $extra > $O/$tag.log 2>&1 < /dev/null
done; echo done > $1.done
