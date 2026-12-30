#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_9/R3
for f in 3 5; do
    for p in 8 12 16; do python -B smooth.py "$f" "$p"; done
    python -B merge.py "$f"
done
python -B outline.py
python -B tail.py
python -B bare.py "$work" 4 5 8 24 cap
for f in 3 5; do python -B bare.py "$work" 4 "$f" 8 16 trial; done
for diag in std flip; do
    for f in 3 5; do python -B bare.py "$work" 5 "$f" 12 24 "$diag"; done
done
for f in 3 5; do
    for n in 4 5; do
        for form in efie cfie; do python -B onepiece.py "$f" "$n" "$form"; done
    done
done
for f in 3 5; do
    for line in 3 5; do python -B detected.py "$f" "$line"; done
done
for key in fins3 swept 3 5; do python -B cases.py "$work" "$key"; done
python -B phase.py
python -B score.py
python -B check.py
