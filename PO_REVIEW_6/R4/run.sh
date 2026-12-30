#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_6/archive.sh
cd PO_REVIEW_6/R4
python -B strict.py
python -B survey.py
for mode in stock diameter separate both quartered; do python -B laws.py "$mode"; done
python -B validation.py
python -B residual.py
python -B score.py
python -B check.py
