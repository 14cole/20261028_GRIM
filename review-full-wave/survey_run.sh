#!/bin/sh
# Isolated D1.2 checks. With no argument, run the whole set.
set -eu
cd "$(dirname "$0")"
case "${1:-all}" in
    verify) exec python verify_survey.py ;;
    all|replacement|switches|memory) ;;
    *) echo "Use all, replacement, switches, memory or verify." >&2; exit 2 ;;
esac
rev=27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29
git cat-file -e "$rev^{commit}" 2>/dev/null || git fetch --no-tags origin "$rev"
dest=$(mktemp -d)
trap 'rm -rf "$dest"' EXIT
git -C .. archive "$rev" GRIM_Backend tools/GHOST/ghost_backend | tar -x -C "$dest"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1
export XDG_CONFIG_HOME="$dest/config" LOCALAPPDATA="$dest/user" QT_QPA_PLATFORM=offscreen MPLBACKEND=QtAgg
export PYTHONPATH="$dest:$dest/tools/GHOST:${PYTHONPATH:-}" D12_TMP="$dest"
mkdir -p data/priority
if [ "${1:-all}" != memory ]; then python inputs.py; fi
case "${1:-all}" in
    replacement) python -u D1_switch.py ;;
    switches) python -u D1_modes.py ;;
    memory) python -u D1_memory.py ;;
    all)
        python -u D1_switch.py
        python -u D1_modes.py
        python -u D1_memory.py
        python verify_survey.py ;;
esac
