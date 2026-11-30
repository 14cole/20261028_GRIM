set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for n in 33 32 34 44; do
  taskset -c 0 python run.py "$1" kite "$n" 1e-4 "kite-n${n}-0.0001-main-six" --six-limits
done
for n in 0 7 8; do
  taskset -c 0 python run.py "$1" kite "$n" 1e-3 "kite-n${n}-0.001-main-six" --six-limits
done
