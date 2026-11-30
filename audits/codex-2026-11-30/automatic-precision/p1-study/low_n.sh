set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for f in 1.5 2.5 3.5 5.5 7.5 10.5; do
  for n in 1 2 3; do
    taskset -c 0 python run.py "$1" kite "$n" 1e-3 "fs-${f}-n${n}" --frequency "$f" --six-limits
  done
done
