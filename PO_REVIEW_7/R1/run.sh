#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/new" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_7/archive.sh
for pair in mid:ca779e923abd5bd064c0163e2d32c6aa815bff30 old:596312f7cd24237c1eed5d1fa55338bdf1d68f03; do
    hash=${pair#*:}
    if ! git cat-file -e "$hash^{commit}" 2>/dev/null; then
        git fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$hash"
    fi
    out="$work/${pair%:*}"
    mkdir -p "$out"
    git archive "$hash" GRIM_Backend tools/GHOST | tar -xf - -C "$out"
done
cd PO_REVIEW_7/R1
python -B repeat.py
python -B mixed.py current
python -B mixed.py partition
python -B graze.py
python -B saved.py
for version in new mid old; do
    GRIM_ROOT="$work/$version" python -B challenge.py "$version"
done
GRIM_ROOT="$work/old" python -B isolate.py "$work/mid"
python -B score.py
python -B check.py
