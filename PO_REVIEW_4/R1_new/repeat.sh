#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../.."
rev=4392375c0745c3a454fab92bd2f0dd13fdcf45be
if ! git cat-file -e "$rev^{commit}" 2>/dev/null; then
    git fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$rev"
fi
git diff --exit-code c7edff98 "$rev" -- GRIM_Backend/po/calculation/{joints,small_roundings}.py
export GRIM_ROOT=$(mktemp -d)
trap 'rm -rf "$GRIM_ROOT"' EXIT
git archive "$rev" GRIM_Backend tools/GHOST | tar xf - -C "$GRIM_ROOT"
for name in stock patched; do
    if [[ "$name" == "patched" ]]; then
        (cd "$GRIM_ROOT" && git apply "$here/../R1/cutoff.patch")
    fi
    rc=0
    python -B PO_REVIEW_3/R2/run.py --write "$here/$name" || rc=$?
    [[ $rc == 1 ]]
done
python -B "$here/confirm.py"
