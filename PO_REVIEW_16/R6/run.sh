#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$work/mpl" XDG_CACHE_HOME="$work/cache"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
(
    cd ../R2
    python -B -c 'import finer,sys; finer.HERE=finer.Path(sys.argv[1]); finer.main()' "$work"
    python -B -c 'import project,sys; project.HERE=project.Path(sys.argv[1]); project.finalize(project.HERE)' "$work"
)
python -B ../R1/solve.py "$work" higher.npz higher
python -B correct.py "$work"
python -B check.py generate
python -B check.py
