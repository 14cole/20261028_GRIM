#!/bin/bash
# usage: edge.sh NAME lo hi key=value ...   planning boundary for base and scoped pricing, then full sweeps just above each boundary under both rules
S=$(cd "$(dirname "$0")/.." && pwd); name=$1; lo=$2; hi=$3; shift 3
for m in base scoped; do python3 $S/s/bis.py $S/t/v2 $S/out/bis $name-$m $lo $hi 14 "$@" meta=$m; done
for m in base scoped; do
  b=$(python3 -c "import json;print('%.9f'%(json.load(open('$S/out/bis/$name-$m.bis.json'))['admitted_at']+0.000009))")
  for p in base scoped; do python3 $S/s/rec.py $S/t/v2 $name-at-$m-run-$p $S/out/run "$@" budget=$b meta=$p | cut -c1-110; done
done
