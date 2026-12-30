#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work"
cd PO_REVIEW_9/R4
bash ../R1/build.sh "$work"
for mode in po option reduced std; do python -B candidate.py "$work" "$mode"; done
for f in 3 5; do
    python -B reference.py "$work" b 15 96 "$f" 2 4 6
    python -B reference.py "$work" c 20 96 "$f" 2 4 6
    python -B reference.py "$work" z 15 192 "$f" 2 4 6
    python -B reference.py "$work" q 15 96 "$f" 3 5 8
    python -B reference.py "$work/enhanced" e 15 96 "$f" 2 4 6
    python -B reference.py "$work/enhanced" d 24 96 "$f" 2 4 6
done
python -B ../assess.py swept
python -B check.py
