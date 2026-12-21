#!/bin/bash
# prodbatch.sh OUT REPEATS "PIN PIPE MODE CLOSE [HOLD]" ...   (two runs at a time)
S=$(cd "$(dirname "$0")/.." && pwd); out=$1; n=$2; shift 2
for i in $(seq $n); do for cell in "$@"; do echo "$cell"; done; done |
  xargs -P ${P:-2} -I{} bash -c 'set -- {}; timeout 120 python3 -B '"$S"'/s/prod.py '"$S"'/t/$1 $2 $3 $4 $5 2>/dev/null | tail -1 || echo "{\"timeout\":\"{}\"}"' >> $out
