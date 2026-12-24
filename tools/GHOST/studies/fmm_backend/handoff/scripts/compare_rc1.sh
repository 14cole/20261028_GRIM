#!/usr/bin/env bash
# Compressed on main and on RC1, and the FMM, one process at a time on the same cases.
#
#   PYTHON=/path/to/python REPO=/path/to/checkout ./compare_rc1.sh EMPTY_WORK_FOLDER      # about 40 minutes
#   CASES="kite 3" SEEDS=0 REPO=... ./compare_rc1.sh EMPTY_WORK_FOLDER                    # about a minute
#
# Leaves an RC1 checkout with a copy of the study in EMPTY_WORK_FOLDER, for rc1_ranks.py,
# memory_by_step.py and rc1_experiment.py. Main often fails on "airfoil 8" (section 2.3).
set -euo pipefail
PYTHON=${PYTHON:-python3}; work=$(cd "$1" && pwd)
CASES=${CASES:-kite 16;kite 32;glass 16;airfoil 8}; SEEDS=${SEEDS:-60}
RC1=bd2e6563600aaa0f3db27dfc3a260e74fa3f165f
handoff=$(cd "$(dirname "$0")/.." && pwd); main=$(dirname "$handoff"); rc1=$work/tools/GHOST/studies/fmm_backend
git -C "$REPO" cat-file -e "$RC1^{commit}" 2>/dev/null || git -C "$REPO" fetch origin "$RC1"
git -C "$REPO" archive "$RC1" tools/GHOST | tar -x -C "$work"
mkdir -p "$(dirname "$rc1")"
cp -r "$main" "$rc1"
one() { # label, study folder, geometry, frequency, method and options
    local label=$1 folder=$2 body=$3 ghz=$4; shift 4
    echo "$label, $body $ghz GHz: $(cd "$folder" && "$PYTHON" pipeline.py "$body" "$ghz" "$@" --angles 361 --batch 64 \
        --reference "$handoff/evidence/fields/$body-$ghz-361.npz" 2>&1 | tail -1)"
}
IFS=';' read -ra cases <<< "$CASES"
for c in "${cases[@]}"; do
    read -r body ghz <<< "$c"
    one "main Compressed" "$main" "$body" "$ghz" compressed
    one "RC1 Compressed" "$rc1" "$body" "$ghz" compressed
    one "FMM compact" "$main" "$body" "$ghz" fmm --profile compact
done
[ "$SEEDS" = 0 ] || (cd "$rc1" && "$PYTHON" acceptance.py airfoil 8 --seeds "$SEEDS")
