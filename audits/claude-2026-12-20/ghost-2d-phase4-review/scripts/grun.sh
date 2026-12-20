#!/bin/bash
# usage: grun.sh LIST PARALLEL OUTDIR     each line: steps separated by '|' run in order; a step is "TREE SCENE ARM TAG key=value ..."
# (OUTDIR is inserted after TAG; a step is skipped when OUTDIR/TAG.json exists). Lines run in parallel, steps of a line in sequence.
export OUTDIR=$3 PYTHONDONTWRITEBYTECODE=1; mkdir -p $OUTDIR; cd "$(dirname "$0")"
group() { IFS='|' read -ra steps <<< "$1"; for s in "${steps[@]}"; do set -- $s; tag=$4; [ -s $OUTDIR/$tag.json ] && continue
  timeout ${STEP_TIMEOUT:-7000} python3 p4.py $1 $2 $3 $4 $OUTDIR "${@:5}" > $OUTDIR/$tag.log 2>&1; done; }; export -f group
grep -v '^#' $1 | grep . | xargs -P $2 -d '\n' -I{} bash -c 'group "$1"' _ {}; echo done > $1.done
