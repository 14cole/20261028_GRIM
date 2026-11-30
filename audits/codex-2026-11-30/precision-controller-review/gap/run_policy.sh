#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
run () {
 kind=$1; g=$2; ghz=$3; ppw=$4; h=$5; l=$6; t=$7; key="runs/${kind}_${g}_${ghz}_w${ppw}h${h}d${l}_${t}"
 if [[ ! -e "$key/record.json" ]]; then taskset -c "${CPU:-3}" python native.py "$root" "$kind" "$g" "$ghz" "$ppw" "$h" "$l" B "$t" "$key"; fi
}
root=$1
for data in 'twin 0.3 4' 'fresh 0.1 3.2' 'fresh 0.5 3.2' 'fresh 1.0 3.2' 'old 0.24 3';do
  read -r scene width frequency <<< "$data"
  for ppw in 20 9;do for tol in 1e-3 1e-4;do run "$scene" "$width" "$frequency" "$ppw" 0 0 "$tol";done;done
done
for data in 'twin 0.3 4' 'fresh 0.1 3.2' 'fresh 0.5 3.2' 'fresh 1.0 3.2'; do
  read -r scene width frequency <<< "$data"
  for lev in '8 4' '12 6' '20 7';do
    read -r mesh_h mesh_d <<< "$lev"
    for tol in 1e-3 1e-4; do run "$scene" "$width" "$frequency" 20 "$mesh_h" "$mesh_d" "$tol";done
  done
done
