#!/bin/bash
# usage: S=<scratch with mainb5 export of b541b71> ./bench.sh <freq> ...     one fresh process per case, 25 min cap each
A=$(cd "$(dirname "$0")" && pwd)
for f in "$@"; do
  for c in "auto:" "single:basis_order=1" "single:basis_order=1,mesh_strategy=local" "single:basis_order=1,mesh_grading=false" \
           "single:basis_order=1,factorization=dense" "single:basis_order=1,factorization=compressed" \
           "auto:factorization=dense" "auto:factorization=compressed" "single:basis_order=2" "single:basis_order=3"; do
    tag=$(echo "$c" | tr ':=,' '___'); timeout 1500 python $A/one.py $S/mainb5 $A/airfoil.geo $f "$c" $A/results/f${f}_$tag || echo "{\"case\": \"$c\", \"frequency\": $f, \"error\": \"timeout_or_crash rc=$?\"}" | tee $A/results/f${f}_$tag.json
  done
  for c in "single:basis_order=1" "single:basis_order=2" "single:basis_order=3" "single:basis_order=3,enforce_mesh_density=false" "single:basis_order=2,enforce_mesh_density=false"; do
    tag=n1_$(echo "$c" | tr ':=,' '___'); timeout 1500 python $A/one.py $S/mainb5 $A/airfoil_n1.geo $f "$c" $A/results/f${f}_$tag || echo "{\"case\": \"n1 $c\", \"frequency\": $f, \"error\": \"timeout_or_crash rc=$?\"}" | tee $A/results/f${f}_$tag.json
  done
done
