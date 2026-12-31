#!/bin/sh
# Run from review-full-wave. GRIM lives only in throwaway archives.
set -eu
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1
export XDG_CONFIG_HOME="$root/config" QT_QPA_PLATFORM=offscreen MPLBACKEND=QtAgg
if [ "$1" = D1 ]; then python inputs.py; fi
for label in first current; do
    case "$label" in
        first) BUILD_SHA=bc94ff54840a872f344c4b451b380e0f2401df7d ;;
        current) BUILD_SHA=9f3ea0a0147df0587cea2e44eb8eae80a0510d09 ;;
    esac
    export BUILD_SHA
    git cat-file -e "$BUILD_SHA^{commit}" 2>/dev/null || git fetch --no-tags origin "$BUILD_SHA"
    dest="$root/$label"
    mkdir "$dest"
    printf '%s\n' "$BUILD_SHA" > "$dest/REVISION"
    if [ "$1" = D1 ]; then
        export LOCALAPPDATA="$dest/user" XDG_CONFIG_HOME="$dest/config" XDG_DATA_HOME="$dest/data"
        git -C .. archive "$BUILD_SHA" GRIM_Backend tools/GHOST/ghost_backend requirements.txt | tar -x -C "$dest"
        PYTHONPATH="$dest:$dest/tools/GHOST:${PYTHONPATH:-}" python -u D1.py "$label"
    else
        git -C .. archive "$BUILD_SHA" GRIM_Backend/po/calculation/native | tar -x -C "$dest"
    fi
done
if [ "$1" = D3 ]; then python -u D3.py "$root"; fi
if [ "$1" = D1 ]; then
    python D1_summary.py
    # Time the follow-up survey in its own process after the two window passes.
    PYTHONPATH="$dest:$dest/tools/GHOST:${PYTHONPATH:-}" python -u D1_survey.py
fi
