#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" TMPDIR="$work" MPLBACKEND=Agg
source PO_REVIEW_8/archive.sh
cd PO_REVIEW_16/R4
for drawing in A B;do
    for method in option po uniform;do
        python -B tabs.py "$drawing" "$method"
    done
done
python -B check.py generate
python -B check.py
