#!/bin/sh
# Test a patch in a clean export. No tracked application files are edited.
set -eu
cd "$(dirname "$0")"
review=$(pwd)
stage=${1:-stale}
case "$stage" in
    stale) set -- GRIM_Backend.tests.test_po_solver ;;
    both|timing) set -- GRIM_Backend.tests.test_po_solver GRIM_Backend.tests.test_po_full_wave ;;
    *) echo "Use stale, both or timing." >&2; exit 2 ;;
esac
rev=27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29
git cat-file -e "$rev^{commit}" 2>/dev/null || git fetch --no-tags origin "$rev"
dest=$(mktemp -d)
trap 'rm -rf "$dest"' EXIT
git -C .. archive "$rev" GRIM_Backend tools/GHOST/ghost_backend requirements.txt | tar -x -C "$dest"
apply_patch_file() {
    git -C "$dest" apply --check "$review/claude/$1"
    git -C "$dest" apply "$review/claude/$1"
}
apply_patch_file 01-refresh-mesh.patch
if [ "$stage" != stale ]; then
    cp "$dest/GRIM_Backend/po/workspace.py" "$dest/after_refresh.py"
    apply_patch_file 02-defer-po.patch
fi
export QT_QPA_PLATFORM=offscreen MPLBACKEND=QtAgg PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
export XDG_CONFIG_HOME="$dest/config" LOCALAPPDATA="$dest/user" D12_TMP="$dest"
export PYTHONPATH="$dest:$dest/tools/GHOST:${PYTHONPATH:-}"
if [ "$stage" = timing ]; then
    mkdir -p data/handoff/both
    python inputs.py
    python -u handoff_timing.py
    exit
fi
out="$review/data/handoff/$stage"
mkdir -p "$out"
(cd "$dest" && python -u -m unittest -v "$@") >"$dest/suite.log" 2>&1 || {
    tail -80 "$dest/suite.log" >&2
    exit 1
}
python handoff_results.py "$dest/suite.log" "$stage"
python inputs.py
python -u handoff_swap.py "$stage"
if [ "$stage" = both ]; then
    python -u handoff_modes.py
    python -u handoff_memory.py
    python -u handoff_timing.py
fi
