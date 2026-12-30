#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" TMPDIR="$work" XDG_CACHE_HOME="$work/cache"
g++ -O3 -std=c++17 -march=native -fPIC -shared ../R1/project.cpp -o "$work/proj.so"
python -B - "$work" <<'PY'
from radiate import field,sys,np,Path
root=Path(sys.argv[1])
k=2*np.pi*10/.299792458
p,ix,lo,hi=field.geo()
for n in [2,3,4,5]:
    z=field.matrix(root/'proj.so',p,lo,hi,k,[n,4,6])
    np.save(root/f'm{n}46_10000.npy',z)
PY
python -B radiate.py "$work" 320 0 4
python -B radiate.py "$work" 364 1.875 5
python -B energy.py "$work"
python -B check.py generate
python -B check.py
