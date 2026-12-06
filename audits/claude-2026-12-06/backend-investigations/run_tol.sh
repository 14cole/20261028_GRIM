#!/bin/bash
# Investigations 1/5 (accuracy constants) and 4 (the existing GHOST_POLYNOMIAL_PAIR switch). Added after the plan, from reading the source.
# Stock references: mesh_air_c8, mesh_chev_c8, mesh_diel_c8. Forced Compressed is not used; Automatic picks Compressed on all three.
S=${S:?}; M=$S/main41; L=$S/ov_tol
run() { name=$1; shift; [ -s results/m_$name.json ] && return; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until [ -s results/m_skip_pent525.json ]; do sleep 20; done
for t in 10 8 6; do
  export GHOST_X_OPTOL=1e-$t GHOST_X_OPLIM=1e-$((t-1)) GHOST_X_SOLVE=1e-$t
  run tol${t}_air  $L results/airfoil.geo 15 --budget 13 --units inches --spy-factor
  run tol${t}_chev $L results/chevron.geo 410 --budget 6 --spy-factor
  run tol${t}_diel $L results/diel_auto.geo 100 --budget 6 --spy-factor
done
unset GHOST_X_OPTOL GHOST_X_OPLIM GHOST_X_SOLVE
export GHOST_POLYNOMIAL_PAIR=auto
run pair_air  $M results/airfoil.geo 15 --budget 13 --units inches
run pair_chev $M results/chevron.geo 410 --budget 6
run pair_diel $M results/diel_auto.geo 100 --budget 6
run pair_pent $M results/pentagon.geo 500 --budget 13
echo finished
