set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# Four cross-surface points per gap width on each smooth circle.
for f in 2.3 15; do
  for d in .25 .5 1 2; do
    python job.py thin 96 --frequency-ghz "$f" --gap-mm "$d"
    python job.py thin 96 --frequency-ghz "$f" --gap-mm "$d" --auto-cross
  done
done
