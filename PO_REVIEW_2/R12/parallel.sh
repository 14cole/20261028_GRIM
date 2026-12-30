#!/bin/bash
# Second replicate. Each method runs in its own single-threaded process, sharing the host.
set -eu
cd "$(dirname "$0")"
ref=$(mktemp -d)
trap 'rm -rf -- "$ref"' EXIT
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 REVIEW_TRIAL=repeat
mkdir -p repeat
python -B bench.py stock "$ref"
pids=()
for method in shapes coats native; do
    python -B bench.py "$method" "$ref" &
    pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
