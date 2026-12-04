#!/bin/bash
# Added after the plan: my own rerun of Codex's two archived tilted-strip grants (4.00 negative, 5.25 positive) on the product,
# then the product's two new test files. Waits for run_diel.sh.
S=${S:?}; P=$S/prod
run() { name=$1; shift; python measure.py results/m_$name.json python cert.py "$@" results/$name > results/log_$name.txt 2>&1; }
until [ -s results/m_diel100_6_prod.json ]; do sleep 20; done
run strip382_525_prod $P results/strip_p30.geo 382 --budget 5.25 --trace
run strip382_400_prod $P results/strip_p30.geo 382 --budget 4.00 --trace
for t in test_certified_dense_retry test_dense_retry_matrix_admission; do
  (cd $P/tools/GHOST && timeout 1500 python -m pytest -q -x tests/$t.py -p no:cacheprovider) > results/log_$t.txt 2>&1; echo "exit $?" >> results/log_$t.txt
done
echo finished
