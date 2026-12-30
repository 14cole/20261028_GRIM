# Source at the repository root with GRIM_ROOT pointing to an empty scratch directory.
rev=41aabfea436872bfef0e7a5c8cd0489cd7363c6a
if ! git cat-file -e "$rev^{commit}" 2>/dev/null; then
    git fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$rev"
fi
mkdir -p "${GRIM_ROOT:?set GRIM_ROOT to a new scratch directory}"
git archive "$rev" GRIM_Backend tools/GHOST | tar -xf - -C "$GRIM_ROOT"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen
