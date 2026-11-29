#!/usr/bin/env bash
set -eu
script_dir=$(cd "$(dirname "$0")" && pwd)
target_tree=$1
cd "$script_dir"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for shape in polygon slot; do
    for method in GHOST Nystrom Nystrom GHOST Nystrom GHOST GHOST Nystrom; do
        python process_pair.py "$target_tree" "$shape" "$method"
    done
done
