#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/base" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" XDG_CONFIG_HOME="$work/config"
source PO_REVIEW_7/archive.sh
cd PO_REVIEW_7/R6
python -B candidate.py "$work/trial"
gzip -dc candidate.patch.gz | cmp - "$work/trial/candidate.patch"
(cd "$work/base" && git apply --check "$work/trial/candidate.patch")
python -B pool.py
for mode in base trial; do
    export GRIM_ROOT="$work/$mode"
    for test in strict submission isolated; do python -B suite.py "$mode" "$test"; done
done
for i in 1 2 3; do python -B combined.py "$i"; done
python -B score.py
python -B check.py
