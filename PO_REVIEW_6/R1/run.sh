#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" QT_QPA_PLATFORM=offscreen
source PO_REVIEW_6/archive.sh
cd PO_REVIEW_6/R1
python -B solve.py stock
python -B solve.py trial
python -B isolated.py
python -B trace.py
python -B score.py
python -B check.py
