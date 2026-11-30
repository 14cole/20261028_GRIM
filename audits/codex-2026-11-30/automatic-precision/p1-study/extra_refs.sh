set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for f in 0.85 1.5 3.5; do
  taskset -c 0 python run.py "$1" kite 144 0 "fs-${f}-ref144p2" --frequency "$f" --reference-order 2
done
taskset -c 0 python run.py "$1" kite 0 .001 fs-2.55-n0 --geometry-scale .3333333333333333 --frequency 2.55 --six-limits --confirm-p3
for n in 96 144; do
  taskset -c 0 python run.py "$1" kite "$n" 0 "fs-2.55-ref${n}" --geometry-scale .3333333333333333 --frequency 2.55 --reference-order 3
done
taskset -c 0 python run.py "$1" kite 144 0 fs-2.55-ref144p2 --geometry-scale .3333333333333333 --frequency 2.55 --reference-order 2
for id in fs-0.85-n0 fs-1.5-n2 fs-2.55-n0 fs-3.5-n6 kite-n33-0.0001-main-six; do
  taskset -c 0 python replay_plain.py "$1" "results/$id"
done
