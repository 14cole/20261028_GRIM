#!/bin/bash
# My geometries (strip tilted +30 deg at 382 GHz, chevron at 410 GHz) and the refusal fixtures. Waits for run_ref.sh.
S=${S:?}; M=$S/main5d; O=$S/ov_inner
run() { name=$1; shift; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until [ -s results/m_pent500_13_inner.json ]; do sleep 20; done
run strip382_13        $M results/strip_p30.geo 382 --budget 13
run strip382_6         $M results/strip_p30.geo 382 --budget 6
run strip382_6_inner   $O results/strip_p30.geo 382 --budget 6 --recovery
run chev410_6          $M results/chevron.geo 410 --budget 6
run chev410_6_inner    $O results/chevron.geo 410 --budget 6 --recovery
run nested18_13        $M results/nested_auto.geo 18 --budget 13
run nested18_13_inner  $O results/nested_auto.geo 18 --budget 13 --recovery
run coated200_6        $M results/coated_auto.geo 200 --budget 6
run coated200_6_inner  $O results/coated_auto.geo 200 --budget 6 --recovery
echo finished
