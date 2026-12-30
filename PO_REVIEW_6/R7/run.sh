#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_6/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_6/R7
for n in 2 3 4; do
    for f in 3 5; do python long.py "$work" "$n" "$f" 24; done
    python long.py "$work" "$n" 10 40
done
for f in 3 5 10; do
    cap=24
    if [[ "$f" == 10 ]]; then cap=40; fi
    python long.py "$work" 3 "$f" "$cap" flip
    python long.py "$work" 5 "$f" "$cap"
    python long.py "$work" 4 "$f" "$cap" double
done
python long.py "$work" 3 10 40 double
for name in po option; do python po.py 3 "$name"; done
python score.py
