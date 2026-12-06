#!/bin/bash
# Investigation 3a. Stock references for pentagon 13 and chevron come from run_mesh.sh (mesh_pent_c8, mesh_chev_c8), airfoil from mesh_air_c8.
S=${S:?}; M=$S/main41; K=$S/ov_skip
run() { name=$1; shift; [ -s results/m_$name.json ] && return; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until [ -s results/m_stall_pent_relax.json ]; do sleep 20; done
run skip_pent13      $K results/pentagon.geo 500 --budget 13 --trace
run skip_strip13     $K results/strip_p30.geo 382 --budget 13 --trace
run stock_strip13    $M results/strip_p30.geo 382 --budget 13 --trace
run skip_strip0_13   $K results/strip_0.geo 382 --budget 13 --trace
run stock_strip0_13  $M results/strip_0.geo 382 --budget 13 --trace
run skip_chev6       $K results/chevron.geo 410 --budget 6 --trace
run skip_air         $K results/airfoil.geo 15 --budget 13 --units inches --trace
run skip_pent525     $K results/pentagon.geo 500 --budget 5.25 --trace
echo finished
