#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_7/archive.sh
cd PO_REVIEW_7/R2
for mode in new union union_flip; do python -B replay.py "$mode"; done
for mode in new union union_flip retry raw; do python -B field.py "$mode"; done
for mode in new retry raw union; do python -B timing.py "$mode"; done
python -B pressure.py
python -B incidence.py
python -B boundary7.py
python -B pipes.py
python -B export7.py
git -C "$GRIM_ROOT" apply --check "$PWD/joint_trial.patch"
python -B report7.py
python -B check.py
