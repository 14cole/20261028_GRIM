#!/bin/bash
# C: rejection reasons on my own fixture (chevron 100 GHz, 1.2 GiB, unrelated memory appearing after the request starts).
# Ballast levels 0.75 and 0.9 GiB were found by trial runs in scratch (0.6 no refusal, 0.75 refusal then Compressed, 0.82 and 0.9 all refused).
S=${S:?}; M=$S/main0d; P=$S/p32
run() { name=$1; shift; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
run c_clean_p32      $P results/chevron.geo 100 --budget 1.2
run c_reject_ok_p32  $P results/chevron.geo 100 --budget 1.2 --ballast-late 0.75
run c_reject_ok_base $M results/chevron.geo 100 --budget 1.2 --ballast-late 0.75
run c_reject_2f_p32  $P results/chevron.geo 100 --budget 1.2 --ballast-late 0.75 --extra-freq 104
run c_fail_p32       $P results/chevron.geo 100 --budget 1.2 --ballast-late 0.9
run c_fail_base      $M results/chevron.geo 100 --budget 1.2 --ballast-late 0.9
echo finished
