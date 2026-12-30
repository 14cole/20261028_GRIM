#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" TMPDIR="$work"
source PO_REVIEW_8/archive.sh
cd PO_REVIEW_13/R9
bash ../../PO_REVIEW_9/R1/build.sh "$work"
python -B wall.py "$work/enhanced"
python -B smooth_run.py
python -B check.py generate
python -B check.py
