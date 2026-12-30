#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" TMPDIR="$work"
source PO_REVIEW_8/archive.sh
cd PO_REVIEW_13/R6
python -B probe.py native snap reverse
python -B trial.py B A C
for name in B_plain rotated rotated_trial; do
    python -B transfer.py "$name"
done
python -B check.py generate
python -B check.py
