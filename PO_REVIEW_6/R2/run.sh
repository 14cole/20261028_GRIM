#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_6/archive.sh
bash PO_REVIEW_3/R1/prepare.sh "$work/kernels"
cd "$here"
python contacts.py
python gaps.py
python boundary.py
for mode in base ray ribbon union union_flip; do
    python body.py "$mode"
done
python full.py "$work/kernels"
for mode in ribbon base; do
    python regress.py "$mode"
done
python borcheck.py
python diagram.py
python score.py
python check.py
