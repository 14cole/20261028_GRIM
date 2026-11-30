set -eu
rdir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for n in 27 29 31 33 35; do
  taskset -c 0 python "$rdir/run.py" "$1" kite "$n" 1e-4 "kite-n${n}-0.0001-main-spot" --strict-rms
done
