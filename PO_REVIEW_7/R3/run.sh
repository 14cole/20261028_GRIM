#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export GRIM_ROOT="$work/src" MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
source PO_REVIEW_7/archive.sh
cd PO_REVIEW_7/R3
python -B make_patch.py > "$work/local.patch"
(cd "$GRIM_ROOT" && git apply --check "$work/local.patch")
for method in sides radius combined quartered stock local; do python -B solve.py "$method"; done
for method in quartered combined stock local; do python -B sweeps.py "$method"; done
for key in offset quad; do
    for method in stock local combined; do python -B scale.py "$key" "$method"; done
done
python -B trace.py
python -B match.py
python -B residual.py
python -B edge_groups.py
python -B edge_probes.py
python -B score.py
python -B check.py
