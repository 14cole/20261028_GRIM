#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" TMPDIR="$work"
source PO_REVIEW_8/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work/coupled"
cd PO_REVIEW_15/R4
for drawing in A B;do
    python -B tabs.py "$drawing" po
    python -B tabs.py "$drawing" uniform
    python -B tabs.py "$drawing" option
    python -B candidate.py "$work/coupled" "$drawing" T
    python -B candidate.py "$work/coupled" "$drawing" F
done
python -B check.py generate
python -B check.py
