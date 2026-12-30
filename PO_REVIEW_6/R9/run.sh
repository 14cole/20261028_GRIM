#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_6/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_6/R9
python study.py
for n in 2 3; do
    for f in 5.15 5.125; do python whole.py "$work" "$n" "$f"; done
done
python score.py
