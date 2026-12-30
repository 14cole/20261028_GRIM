#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/new" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_8/R4
bash jobs.sh "$work"
bash fine.sh "$work"
bash which.sh "$work"
for m in po option; do python -B tabpair.py "$m"; done
python -B score.py
python -B resolution.py
bash swept/run.sh "$work"
python -B check.py
