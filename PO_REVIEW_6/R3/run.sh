#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submission" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_6/archive.sh
for revision in c44a60f4289a477926721adc829b2c372f83be0b b06e2aa8676a27a336e9499051c8298bbcd0735f 1c7f521534e6c12855319d259b890310b74055d9; do
    if ! git cat-file -e "$revision^{commit}" 2>/dev/null; then
        git fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$revision"
    fi
    mkdir -p "$work/${revision:0:7}"
    git archive "$revision" GRIM_Backend tools/GHOST | tar -xf - -C "$work/${revision:0:7}"
done
cd "$here"
python replay.py "$work/c44a60f" old
python replay.py "$work/b06e2aa" bevel
python replay.py "$work/1c7f521" split
python replay.py "$GRIM_ROOT" native
python replay.py "$GRIM_ROOT" fallback
python phase.py
python score.py
python check.py
