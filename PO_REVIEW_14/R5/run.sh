#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_9/R1/build.sh "$work"
g++ -O3 -march=native -std=c++17 -shared -fPIC inside.cpp -o "$work/inside.so"
for tag in center offset;do
    f=10000
    if [[ $tag == offset ]];then f=10000.028;fi
    python -B build.py "$work" "$tag" "$f"
    python -B test.py "$work" "$tag"
    if [[ $tag == center ]];then
        for trial in plain inside;do python -B bench.py "$work" "$trial";done
    fi
    rm -- "$work/$tag.raw"
done
python -B check.py generate
python -B check.py
