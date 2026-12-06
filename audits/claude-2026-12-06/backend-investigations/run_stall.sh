#!/bin/bash
# Investigation 3b (and factor sizes for 1 and 5). Overlay ov_gmres is stock unless GHOST_X_* is set. Waits for run_mesh.sh.
S=${S:?}; G=$S/ov_gmres
run() { name=$1; shift; [ -s results/m_$name.json ] && return; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until [ -s results/m_mesh_pent_c24.json ]; do sleep 20; done
run stall_strip_stock  $G results/strip_p30.geo 382 --budget 13 --mode compressed --spy-factor --trace
GHOST_X_PROGRESS=0.98 GHOST_X_CAP=600 run stall_strip_relax $G results/strip_p30.geo 382 --budget 13 --mode compressed --spy-factor --trace
run stall_chev_stock   $G results/chevron.geo 410 --budget 13 --mode compressed --spy-factor --trace
run stall_air_stock    $G results/airfoil.geo 15 --budget 13 --units inches --mode compressed --spy-factor --trace
run stall_pent_stock   $G results/pentagon.geo 500 --budget 13 --mode compressed --spy-factor --trace
GHOST_X_PROGRESS=0.98 GHOST_X_CAP=600 run stall_pent_relax $G results/pentagon.geo 500 --budget 13 --mode compressed --spy-factor --trace
echo finished
