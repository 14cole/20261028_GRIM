#!/bin/bash
set -eu
cd "$(dirname "$0")"
ref=$(mktemp -d)
trap 'rm -rf -- "$ref"' EXIT
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for method in stock native coats shapes; do
  python -B bench.py "$method" "$ref"
done
python -B survey.py
python -B weak.py
