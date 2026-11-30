set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for f in 1.5 2.5 3.5 5.5 7.5 10.5; do
  for n in 0 4 5 6 7 8 10 13; do
    taskset -c 0 python run.py "$1" kite "$n" 1e-3 "fs-${f}-n${n}" --frequency "$f" --six-limits
  done
  for n in 96 144; do
    taskset -c 0 python run.py "$1" kite "$n" 0 "fs-${f}-ref${n}" --frequency "$f" --reference-order 3
  done
done
