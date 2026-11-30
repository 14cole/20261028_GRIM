#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for f in 3 3.5 3.8 3.9 4 4.1 4.2 4.4 4.7; do
  if [[ ! -e "scan/N${f}/record.json" ]]; then taskset -c "${CPU:-3}" python reference.py twin .3 "$f" 4 7 5 30 "scan/N${f}"; fi
  if [[ ! -e "scan/B${f}/record.json" ]]; then taskset -c "${CPU:-3}" python native.py "$1" twin .3 "$f" 20 0 0 B 1e-3 "scan/B${f}"; fi
done
