#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/new" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_8/R7
for span in {14..34..2}; do python -B family.py "$work" "$span"; done
for span in 28 30 32 34; do python -B refine.py "$work" "$span"; done
for method in rule po option; do python -B isolate.py "$work" "$method"; done
python -B score.py
python -B paired.py
python -B check.py
