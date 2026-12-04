# R=<repo root> bash run_more.sh    tilted strips, shipped Automatic, and a grant below the Dense forecast
set -u
run() { name=$1; mode=$2; shift 2; python measure.py results/m_${name}_$mode.json "$@" --out results/${name}_$mode 2>&1 | tail -1 | cut -c1-330; }
for n in strip_p30 strip_m30; do base="--root $R --geo results/strip8000${n#strip}.geo --freq 228.41 --budget 13"
  run $n dense python tol.py $base --factorization dense; run $n stock python tol.py $base; run $n regroup30 python regroup.py $base; done
run pec8k automatic python tol.py --root $R --geo results/pec8000.geo --freq 250 --budget 13 --factorization automatic
run pec16k automatic python tol.py --root $R --geo results/pec16000.geo --freq 500 --budget 13 --factorization automatic
b="--root $R --geo results/pec16000.geo --freq 500 --budget 6"
run pec16k_6g dense python tol.py $b --factorization dense
run pec16k_6g automatic python tol.py $b --factorization automatic
run pec16k_6g stock python tol.py $b
run pec16k_6g regroup30 python regroup.py $b
