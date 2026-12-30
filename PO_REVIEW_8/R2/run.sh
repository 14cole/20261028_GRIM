#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/new" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_8/R2
for job in '5 16 high' '6 12 high' '6 16 high' '6 16 reverse' '6 16 finer' '7 16 high'; do
    python -B solve.py "$work" $job
done
python -B tab.py
python -B score.py
python -B check.py
