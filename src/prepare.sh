#!/usr/bin/env bash
# Source from the scratch copy of the kit. All writes go to new directories.
set -eu
: "${REPO:?Set REPO to a local GHOST repository with the pinned revision}"
: "${P:?Set P to the absolute Python executable}"
: "${R:?Set R to an absolute, empty, executable scratch directory}"
export R REPO P
export BASE="$R/base" F="$R/native" Q="$R/both" Y="$R/schedule" L="$R/linked" B="$R/linkedpool"
export G="$BASE" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$G:$PWD/src"
pin=9031e3af37857db4cd78c330b57722d0f03885a4
mkdir -p raw bench tables "$R"
for g in "$BASE" "$F" "$Y" "$Q" "$L" "$B";do
    mkdir "$g"
    git -C "$REPO" archive "$pin:tools/GHOST" | tar xf - -C "$g"
done
for g in "$Y" "$Q" "$B";do
    "$P" -B src/build.py "$g"
    "$P" -B src/reserve.py "$g"
    "$P" -B src/floor.py "$g"
done
for g in "$F" "$Q";do
    "$P" -B src/build_near.py "$g"
done
for g in "$L" "$B";do
    "$P" -B src/integrate.py "$g"
    "$P" -IB src/compile.py "$g"
done
"$P" -IB src/patch_check.py
for mode in compiled older missing disabled;do
    G="$L" "$P" -IB src/parity.py "$mode" >"bench/$mode.json"
done
