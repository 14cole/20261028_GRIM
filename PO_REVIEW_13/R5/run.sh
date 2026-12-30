#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" TMPDIR="$work"
source PO_REVIEW_8/archive.sh
bash PO_REVIEW_9/R1/build.sh "$work"
cd PO_REVIEW_13/R5
python -B observe.py po
python -B observe.py option
for name in compact F871 S24; do
    python -B drawing.py "$work/enhanced" "$name"
done
python -B check.py generate
python -B check.py
