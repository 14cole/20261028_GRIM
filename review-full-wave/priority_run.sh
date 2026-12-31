#!/bin/sh
set -eu
cd "$(dirname "$0")"
rev=27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29
git cat-file -e "$rev^{commit}" 2>/dev/null || git fetch --no-tags origin "$rev"
dest=$(mktemp -d)
trap 'rm -rf "$dest"' EXIT
git -C .. archive "$rev" GRIM_Backend tools/GHOST/ghost_backend | tar -x -C "$dest"
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1
export XDG_CONFIG_HOME="$dest/config" QT_QPA_PLATFORM=offscreen MPLBACKEND=QtAgg
python inputs.py
PYTHONPATH="$dest:$dest/tools/GHOST:${PYTHONPATH:-}" python -u D1_priority.py
