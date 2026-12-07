#!/bin/bash
# Targeted follow-up: coarse per-primitive meshes (N=1, N=2) at high order with density enforcement off, and Automatic, at higher frequencies.
A=$(cd "$(dirname "$0")" && pwd)
run() { f=$1; geo=$2; pre=$3; c=$4; tag=$pre$(echo "$c" | tr ':=,' '___'); timeout 1500 python $A/one.py $S/mainb5 $A/$geo $f "$c" $A/results/f${f}_$tag || echo "{\"case\": \"$pre$c\", \"frequency\": $f, \"error\": \"timeout_or_crash\"}" | tee $A/results/f${f}_$tag.json; }
for f in 10 18; do
  for c in "single:basis_order=2,enforce_mesh_density=false" "single:basis_order=3,enforce_mesh_density=false"; do run $f airfoil_n1.geo n1_ "$c"; run $f airfoil_n2.geo n2_ "$c"; done
  run $f airfoil_n1.geo n1_ "single:basis_order=3,enforce_mesh_density=false,factorization=dense"
done
run 10 airfoil.geo "" "auto:factorization=dense"
run 18 airfoil.geo "" "auto:"
for f in 2 5; do for c in "single:basis_order=2,enforce_mesh_density=false" "single:basis_order=3,enforce_mesh_density=false"; do run $f airfoil_n2.geo n2_ "$c"; done; done
