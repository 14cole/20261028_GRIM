#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for g in 0.1 0.5 1.0 0.3; do
  kind=fresh; ghz=3.2; if [[ "$g" == 0.3 ]]; then kind=twin; ghz=4; fi
  for lev in '9 6' '16 8' '26 8' '38 8'; do
    read -r h l <<< "$lev"
    key="references/${kind}_${g}_${ghz}_G${h}d${l}"
    if [[ ! -f "$key/record.json" ]]; then taskset -c "${CPU:-3}" python native.py "$1" "$kind" "$g" "$ghz" 20 "$h" "$l" P3 1e-4 "$key"; fi
  done
done
