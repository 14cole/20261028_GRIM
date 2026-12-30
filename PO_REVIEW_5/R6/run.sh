#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" QT_QPA_PLATFORM=offscreen
mkdir -p "$GRIM_ROOT"
rev=47475c6356cc33a910cb4a419c90cafe2df011e0
if ! git cat-file -e "$rev^{commit}" 2>/dev/null; then
    git fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$rev"
fi
git -C ../.. archive "$rev" GRIM_Backend tools/GHOST | tar -xf - -C "$GRIM_ROOT"
for key in one pair four; do
    for method in po option; do python -B tab.py "$key" 4 "$method"; done
done
python -B evaluate.py
