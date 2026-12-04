# R=<repo root> bash run_main.sh     dense / stock / regrouped(30) for every fixture, each in a fresh measured process
set -u
run() { # name mode cmd...
  name=$1; mode=$2; shift 2
  python measure.py results/m_${name}_$mode.json "$@" --out results/${name}_$mode 2>&1 | tail -1 | cut -c1-330
}
one() { # name geo freq
  base="--root $R --geo results/$2.geo --freq $3 --budget 13"
  run $1 dense python tol.py $base --factorization dense
  run $1 stock python tol.py $base
  run $1 regroup30 python regroup.py $base
}
one refuse18 nested1200 18; one refuse24 nested1200 24
one pec8k pec8000 250; one strip strip8000 228.41; one chevron chevron10000 123.38; one coated coated3000 65
one pec8k_low pec8000 62.5; one diel12k diel6000 94
for d in 15 45 60 90; do ORDER_DEG=$d run pec8k regroup$d python regroup.py --root $R --geo results/pec8000.geo --freq 250 --budget 13; done
one pec16k pec16000 500
for d in 15 45 60 90; do ORDER_DEG=$d run pec16k regroup$d python regroup.py --root $R --geo results/pec16000.geo --freq 500 --budget 13; done
