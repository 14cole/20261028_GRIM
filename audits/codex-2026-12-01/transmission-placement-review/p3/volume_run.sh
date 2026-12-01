#!/bin/bash
set -eu
cd "$(dirname "$0")"
for params in '4 10 8' '4 15 11' '4 19 13'; do
  read -r p ppw d <<< "$params"
  for case in step slot; do
    freq=5.4
    if [ "$case" = slot ]; then freq=4.8; fi
    o="results/$case-FEM-$p-$ppw-$d"
    python volume_source/solve.py "inputs/$case.geo" "$freq" "$p" "$ppw" "$d" "$o" --max-dofs 150000 > "$o.log" 2>&1
  done
done
