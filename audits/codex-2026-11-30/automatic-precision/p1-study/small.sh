set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for f in 0.35 0.45 0.55 0.65 0.75 0.85; do
  taskset -c 0 python run.py "$1" kite 0 1e-3 "fs-${f}-n0" --frequency "$f" --six-limits
  for n in 96 144; do
    taskset -c 0 python run.py "$1" kite "$n" 0 "fs-${f}-ref${n}" --frequency "$f" --reference-order 3
  done
done
