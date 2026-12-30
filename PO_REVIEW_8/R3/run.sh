#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/new" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_8/R3
python -B terms.py
for n in 4 5; do
    for f in 3 5; do python -B controls.py "$work" "$n" "$f"; done
done
python -B score.py
bash wings/run.sh "$work"
python -B check.py
