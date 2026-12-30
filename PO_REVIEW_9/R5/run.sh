#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
cd PO_REVIEW_9
bash R1/build.sh "$work"
python -B extra.py "$work/enhanced" 10 c 20 96 2 4 6
python -B extra.py "$work/enhanced" 10 d 24 96 2 4 6
python -B extra.py "$work/enhanced" 10 q 20 96 3 5 8
python -B extra.py "$work/enhanced" 10 az 20 192 2 4 6
python -B extra.py "$work/enhanced" 10 dense 32 96 2 4 6
for p in 8 12; do python -B R5/skin.py "$p"; done
python -B finer.py 10
python -B R5/check.py generate
