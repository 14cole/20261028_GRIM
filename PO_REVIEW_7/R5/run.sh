#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_7/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_7/R5
for f in 3 5 10; do
    for n in 4 5 6; do python fixed.py "$work" "$n" "$f" 12; done
    python fixed.py "$work" 5 "$f" 12 flip
    python fixed.py "$work" 5 "$f" 12 quad
    if [[ $f == 10 ]]; then
        for n in 4 5; do python fixed.py "$work" "$n" "$f" 16; done
    else
        python fixed.py "$work" 5 "$f" 8
    fi
done
for m in po option; do python tab.py "$m"; done
python score.py
python check.py
