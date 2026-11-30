#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for g in 0.1 0.5 1.0 0.3; do
  kind=fresh; ghz=3.2; if [[ "$g" == 0.3 ]]; then kind=twin; ghz=4; fi
  for lev in '4 7 5 30' '5 10 6 42' '6 13 7 50'; do
    read -r h l p q <<< "$lev"
    key="references/${kind}_${g}_${ghz}_N${l}"
    if [[ ! -f "$key/fields.npz" ]]; then taskset -c "${CPU:-3}" python reference.py "$kind" "$g" "$ghz" "$h" "$l" "$p" "$q" "$key"; fi
  done
done
