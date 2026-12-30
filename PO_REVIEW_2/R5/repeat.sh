#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../.." && pwd)"
git -C "$root" diff --exit-code c7edff98ee165cc1e925faa015015b7656e497e1 -- GRIM_Backend tools/GHOST
work="$(mktemp -d)"
trap 'rm -f "$work"/{kernel.cpp,independent.py,kernel.so,LICENSE.txt,IIIA.zip,IVA.zip,IVB.zip,IVC.zip} "$work"/{po,efie}_*.npy; rmdir "$work"' EXIT
cd "$work"
export PYTHONPATH="$work:$root:$root/tools/GHOST"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python "$here/sources.py"
g++ -O3 -march=native -std=c++17 -shared -fPIC kernel.cpp -o kernel.so
python "$here/almond.py" po efie
python "$here/report.py"
