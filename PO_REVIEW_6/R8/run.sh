#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_6/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_6/R8
python family.py "$work" 0 -3 7 -2 6 -1 5 1 4 2 3
python fine.py "$work" 4 5 6 7
python score.py
