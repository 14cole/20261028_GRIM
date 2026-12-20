#!/bin/bash
# usage: rrun.sh LIST PARALLEL OUTDIR SCRIPT   each line: TREE_NAME TAG key=value ...   (skips tags that already have a JSON)
R=$(cd "$(dirname "$0")/.." && pwd); export R OUTDIR=$3 SCRIPT=${4:-rec.py} PYTHONDONTWRITEBYTECODE=1; mkdir -p $OUTDIR
one() { set -- $1; [ -s $OUTDIR/$2.json ] && return; timeout ${STEP_TIMEOUT:-3000} python3 $R/s/$SCRIPT $R/t/$1 $2 $OUTDIR "${@:3}" > $OUTDIR/$2.log 2>&1; }; export -f one
grep -v '^#' $1 | grep . | xargs -P $2 -d '\n' -I{} bash -c 'one "$1"' _ {}; echo done > $1.done
