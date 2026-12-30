#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submission" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source "$here/../R3/archive.sh"
cd "$here"
python search.py
for mode in submission independent both; do
    python replay.py "$mode"
    python selected.py "$mode"
done
python trace.py
python single.py
python strict.py
python cross.py
python score.py
python check.py
