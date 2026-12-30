# Source this helper from the repository root. The caller owns the temporary tree.
rev=47475c6356cc33a910cb4a419c90cafe2df011e0
if ! git cat-file -e "$rev^{commit}" 2>/dev/null; then
    git fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$rev"
fi
mkdir -p "$GRIM_ROOT"
git archive "$rev" GRIM_Backend tools/GHOST | tar -xf - -C "$GRIM_ROOT"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
