#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submitted" GHOST_ROOT="$work/ghost" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_8/archive.sh
archive_review 0d8c82042370d2dd04815b8040811fb09d57171b "$GHOST_ROOT"
cd PO_REVIEW_8/R5
python -B series.py
python -B bor.py 16 32
python -B surface.py sphere
for style in whole mixed rings pairs remove matched split shift fine; do python -B wall.py "$style"; done
python -B union.py union flip
python -B pieces.py
for f in 3 6 10; do python -B surface.py ABC "$f"; done
python -B summarize.py
python -B figures.py
python -B check.py
