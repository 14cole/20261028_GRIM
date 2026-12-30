# Source from the root of the review checkout, with GRIM_ROOT in fresh scratch space.
archive_review() {
    if ! git cat-file -e "$1^{commit}" 2>/dev/null; then
        git fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$1"
    fi
    mkdir -p "$2"
    git archive "$1" GRIM_Backend tools/GHOST | tar -xf - -C "$2"
}
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 QT_QPA_PLATFORM=offscreen
archive_review 153e3a44f76f37cbc9c5ed317077da4fc6289f6e "${GRIM_ROOT:?set GRIM_ROOT to a new scratch directory}"
