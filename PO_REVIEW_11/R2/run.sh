#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
cd PO_REVIEW_11/R2
python -B same_nodes.py
for f in 9.95 10.05;do
    python -B control.py "$f" 8 smooth
    python -B control.py "$f" 10 smooth
    python -B control.py "$f" 8 efie
    python -B control.py "$f" 10 efie
done
for p in 8 12;do
    python -B control.py 10 "$p" cfie
    python -B control.py 10 "$p" efie
done
python -B check.py generate
python -B check.py
