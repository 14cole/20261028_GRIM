#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/submission" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache" TMPDIR="$work"
source PO_REVIEW_6/archive.sh
before=1c7f521534e6c12855319d259b890310b74055d9
if ! git cat-file -e "$before^{commit}" 2>/dev/null; then
    git fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$before"
fi
mkdir -p "$work/before"
git archive "$before" GRIM_Backend tools/GHOST | tar -xf - -C "$work/before"
cd "$here"
for suite in fins vehicles; do
    python study.py "$work/before" original "$suite"
    python study.py "$GRIM_ROOT" native "$suite"
done
python fields.py
python score.py
python check.py
