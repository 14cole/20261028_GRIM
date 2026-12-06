#!/bin/bash
# Investigation 3b, added after seeing that the inverse does not reduce the error at all on stalling shapes:
# singular values of diagonal sub-blocks of the quadratic-mesh operator in the inverse tree's order. Stops at the first inverse build.
S=${S:?}; M=$S/main41
run() { name=$1; shift; [ -s results/$name.json ] && return; python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until [ -s results/m_skip_pent525.json ]; do sleep 20; done
run sub_strip  $M results/strip_p30.geo 382 --budget 13 --mode compressed --spy-factor --subcond
run sub_strip0 $M results/strip_0.geo 382 --budget 13 --mode compressed --spy-factor --subcond
run sub_pent   $M results/pentagon.geo 500 --budget 13 --mode compressed --spy-factor --subcond
run sub_chev   $M results/chevron.geo 410 --budget 13 --mode compressed --spy-factor --subcond
run sub_air    $M results/airfoil.geo 15 --budget 13 --units inches --mode compressed --spy-factor --subcond
run sub_diel   $M results/diel_auto.geo 100 --budget 13 --mode compressed --spy-factor --subcond
echo done > results/sub_done.txt
