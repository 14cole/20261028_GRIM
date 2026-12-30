#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" XDG_CONFIG_HOME="$work/config"
source PO_REVIEW_8/archive.sh
cd PO_REVIEW_8/R6
for method in stock pose planar; do python -B motion.py "$method"; done
for method in stock pose planar; do python -B physical.py "$method"; done
for method in stock trial parent; do python -B corners.py "$method"; done
for method in stock trial; do python -B metal.py "$method"; done
for method in stock pose planar; do python -B cross.py "$method"; done
python -B score.py
python -B score.py --cross
python -B check.py
