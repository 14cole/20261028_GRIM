#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/new" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
archive_review 41aabfea436872bfef0e7a5c8cd0489cd7363c6a "$work/base"
archive_review 1790bfb6232d10ba067d3589481c34472f7ba47c "$work/mid"
cd PO_REVIEW_8/R1
for mode in base mid new union; do
    if [[ $mode = union ]]; then export GRIM_ROOT="$work/new"; else export GRIM_ROOT="$work/$mode"; fi
    if [[ $mode = mid || $mode = new ]]; then python -B repeat.py "$mode"; fi
    python -B round8.py "$mode"
    python -B slant8.py "$mode"
    python -B rim8.py "$mode"
done
python -B round8.py ghost
for mode in mid new; do GRIM_ROOT="$work/$mode" python -B sides.py "$mode"; done
python -B report.py
python -B density.py
python -B check.py
