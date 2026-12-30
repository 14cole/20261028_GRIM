#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
root=$(cd ../.. && pwd)
rev=47475c6356cc33a910cb4a419c90cafe2df011e0
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$tmp/mpl" XDG_CACHE_HOME="$tmp/cache"
if ! git -C "$root" cat-file -e "$rev^{commit}" 2>/dev/null; then
    git -C "$root" fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$rev"
fi
export GRIM_ROOT="$tmp/submitted"
mkdir -p "$GRIM_ROOT"
git -C "$root" archive "$rev" GRIM_Backend tools/GHOST | tar -xf - -C "$GRIM_ROOT"
bash ../../PO_REVIEW_3/R1/prepare.sh "$tmp/max"
python diagnostic.py
python full.py "$tmp/max"
GRIM_ROOT="$root" python replay.py old
for method in submitted union probe; do python replay.py "$method"; done
python score.py
