#!/usr/bin/env bash
set -euo pipefail
: "${GRIM_ROOT:?Set GRIM_ROOT to baseline 0ebf027}"
: "${SURVEY:?Set SURVEY to Claude's methods-survey directory at 0914b0a in the full audits tree}"
P=${PYTHON:-python}; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for row in 'u ref 3 8 --ppw 6' 'u ref 3 12 --ppw 10' 'square ref 3 7 --ppw 4' 'square ref 3 9 --ppw 7' 'square ref 3 8 --ppw 5 --offset 1e-5' \
           'u candidate 6 6' 'u candidate 6 6 --fix inside' 'u candidate 8 8' 'u candidate 8 8 --fix inside' 'u candidate 9 9' 'u candidate 10 10' 'u candidate 11 11' \
           'square candidate 6 3' 'square candidate 6 3 --fix extra' 'square candidate 8 6' 'square candidate 8 6 --fix extra' 'square candidate 9 7' 'square candidate 6 3 --offset 1e-5'; do
 read -ra opts <<< "$row"; "$P" resonant.py "${opts[@]}"
done
"$P" original.py u 6 6
"$P" original.py square 6 3
"$P" score.py
