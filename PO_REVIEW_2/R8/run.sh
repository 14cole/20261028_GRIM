#!/usr/bin/env bash
# Pass the prior review's followup directory or fetch that pinned commit in a temporary repo.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export MPLCONFIGDIR="$tmp/mpl" XDG_CACHE_HOME="$tmp/cache"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
if [[ $# == 1 ]]; then
  archive=$(cd "$1" && pwd)
else
  git init -q "$tmp/prior"
  git -C "$tmp/prior" fetch -q --depth=1 https://github.com/14cole/20261028_GRIM.git 74a63159f82d4c92bb5e8c67fb76d7826c12a29f
  git -C "$tmp/prior" checkout -q FETCH_HEAD -- PO_SOLVER_CROSS_REVIEW/followup
  archive="$tmp/prior/PO_SOLVER_CROSS_REVIEW/followup"
fi
python -B "$here/wave.py" "$archive"
python -B "$here/bounce.py" "$archive"
python -B "$here/moves.py" "$archive"
python -B "$here/score.py"
python -B "$here/move_score.py"
