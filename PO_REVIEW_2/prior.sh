#!/usr/bin/env bash
# Run a review using the immutable Round 1 review tree as an external dependency.
set -euo pipefail
cd "$(dirname "$0")/.."
source_id=74a63159f82d4c92bb5e8c67fb76d7826c12a29f
if ! git cat-file -e "$source_id^{commit}" 2>/dev/null; then
    git fetch --no-tags --depth=1 https://github.com/14cole/20261028_GRIM.git "$source_id"
fi
git diff --exit-code c7edff98ee165cc1e925faa015015b7656e497e1 -- GRIM_Backend tools/GHOST
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
git archive "$source_id" PO_SOLVER_CROSS_REVIEW | tar -xf - -C "$tmp"
root="$tmp/PO_SOLVER_CROSS_REVIEW"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
case "$1" in
    R1) bash PO_REVIEW_2/R1/run.sh "$root/core";;
    R3) python PO_REVIEW_2/R3/test.py "$root/core";;
    R4) bash PO_REVIEW_2/R4/run.sh "$root/followup/maxwell";;
    R6) python PO_REVIEW_2/R6/run.py "$root/core" sweep span nose opening tip
        python PO_REVIEW_2/R6/count.py "$root/core"
        python PO_REVIEW_2/R6/evaluate.py;;
    R7) python PO_REVIEW_2/R7/components.py "$root/core"
        python PO_REVIEW_2/R7/evaluate.py;;
    R7-plane) python PO_REVIEW_2/R7/distance.py "$root/core" four straight
        python PO_REVIEW_2/R7/distance.py;;
    R8-F6) python PO_REVIEW_2/R8/f6.py "$root/followup"
        python PO_REVIEW_2/R8/f6_score.py;;
    *) echo "Unknown experiment" >&2; exit 2;;
esac
