#!/usr/bin/env bash
# Source from a fresh checkout of this research kit. R must be empty.
set -eu
: "${REPO:?Set REPO to a GHOST git checkout containing the pin}"
: "${P:?Set P to an absolute Python path}"
: "${R:?Set R to an empty absolute scratch directory}"
export R P REPO
export BASE="$R/base/tools/GHOST" Q="$R/qr/tools/GHOST" X="$R/test/tools/GHOST"
export G="$BASE" PYTHONPATH="$BASE:$PWD/src" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
pin=9031e3af37857db4cd78c330b57722d0f03885a4
for name in base test qr;do if [ -e "$R/$name" ];then echo "Use an empty scratch tree" >&2; return 2;fi;done
mkdir -p "$R"
mkdir -p raw
for name in base test qr; do
  mkdir "$R/$name"
  git -C "$REPO" archive "$pin" tools/GHOST | tar xf - -C "$R/$name"
done
patchfile="$PWD/correction.patch"
echo "adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c  $patchfile" | sha256sum -c -
(cd "$R/qr" && git -c core.autocrlf=false apply --check "$patchfile" && git -c core.autocrlf=false apply "$patchfile")
(cd "$R/test" && git -c core.autocrlf=false apply "$patchfile")
"$P" -IB src/consistent.py "$X" "$R/regenerated.patch"
cmp consistency.patch "$R/regenerated.patch"
(cd "$R/qr" && git -c core.autocrlf=false apply --check "$OLDPWD/consistency.patch")
