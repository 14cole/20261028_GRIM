#!/bin/bash
# Coated conductor at a size where a backend fits (looking for a conditioning refusal on a Compressed mesh), and the untilted strip.
S=${S:?}; M=$S/main5d; O=$S/ov_inner
run() { name=$1; shift; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
run coated120_4        $M results/coated_auto.geo 120 --budget 4
run coated120_4_inner  $O results/coated_auto.geo 120 --budget 4 --recovery
run strip0_382_6       $M results/strip_0.geo 382 --budget 6
run strip0_382_6_inner $O results/strip_0.geo 382 --budget 6 --recovery
echo finished
