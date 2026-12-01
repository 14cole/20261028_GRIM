#!/bin/bash
set -eu
cd "$(dirname "$0")"
for spec in 'slot uniform 180 0' 'slot uniform 270 0' 'slot rule 5 8' 'slot uniform 100 0' 'step uniform 12 0' 'step rule 5 8' 'step auto 20 0' 'slot uniform 100 0' 'slot rule 5 8' 'step auto 20 0' 'step rule 5 8' 'step uniform 12 0'; do
  read -r c v n d <<< "$spec"
  out="results/$c-1-$v-$n-$d-priced1"
  if [ -f "$out.host.json" ];then out="results/$c-1-$v-$n-$d-priced2";fi
  python timed.py "$out" job.py "$c" 1 "$v" "$n" "$d" "$out" > "$out.log" 2>&1
done
