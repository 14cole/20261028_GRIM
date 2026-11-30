#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for lev in '8 4' '12 6' '20 7'; do
  read -r h l <<< "$lev"
  for kind in unaligned shifted; do
    scene=twin; hh=-$h;if [[ "$kind" == shifted ]]; then scene=twin_shift;hh=$h;fi
    key="ablate/${kind}_h${h}d${l}"; if [[ ! -e "$key/record.json" ]]; then taskset -c "${CPU:-3}" python native.py "$1" "$scene" .3 4 20 "$hh" "$l" B 1e-4 "$key"; fi
  done
done
