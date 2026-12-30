#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work"
bash PO_REVIEW_9/R1/build.sh "$work"
cd PO_REVIEW_10/R5
python -B audit.py
for mode in po option;do python -B drawing.py "$work" "$mode";done
for f in 3 5; do
    for mode in compact reduced; do python -B drawing.py "$work" "$mode" "$f"; done
    for grid in C D order angle;do python -B drawing.py "$work/enhanced" whole "$f" "$grid"; done
done
python -B drawing.py "$work" direct 5
python -B check.py generate
python -B check.py
