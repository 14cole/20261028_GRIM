#!/bin/bash
# Investigation 2. Stock (no flag) from the plain export; coarser starts from the overlay whose only change is the cap.
S=${S:?}; M=$S/main41; O=$S/ov_coarse
run() { name=$1; shift; [ -s results/m_$name.json ] && return; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
run mesh_air_c8   $M results/airfoil.geo 15 --budget 13 --units inches --trace
for c in 12 16 24; do run mesh_air_c$c $O results/airfoil.geo 15 --budget 13 --units inches --trace --start-coarsening $c; done
run mesh_chev_c8  $M results/chevron.geo 410 --budget 6 --trace
for c in 12 16 24; do run mesh_chev_c$c $O results/chevron.geo 410 --budget 6 --trace --start-coarsening $c; done
run mesh_diel_c8  $M results/diel_auto.geo 100 --budget 6 --trace
for c in 12 16 24; do run mesh_diel_c$c $O results/diel_auto.geo 100 --budget 6 --trace --start-coarsening $c; done
run mesh_pent_c8  $M results/pentagon.geo 500 --budget 13 --trace
for c in 12 16 24; do run mesh_pent_c$c $O results/pentagon.geo 500 --budget 13 --trace --start-coarsening $c; done
echo finished
