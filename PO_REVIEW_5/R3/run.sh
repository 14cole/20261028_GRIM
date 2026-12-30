#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submission" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source "$here/archive.sh"
cd "$here"
for mode in submission trial; do
    python previous.py "$mode"
    python contact.py "$mode"
    python strict.py "$mode"
done
python score.py
python check.py
