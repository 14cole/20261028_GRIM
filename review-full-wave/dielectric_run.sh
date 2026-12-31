#!/bin/sh
# Called by run.sh from the review directory, using a pinned copy of UPD-275.
set -eu
rev=9f3ea0a0147df0587cea2e44eb8eae80a0510d09
if [ -z "${FW_TREE:-}" ]; then
    git cat-file -e "$rev^{commit}" 2>/dev/null || git fetch --no-tags origin "$rev"
    FW_TREE=$(mktemp -d)
    export FW_TREE
    trap 'rm -rf "$FW_TREE"' EXIT
    git -C .. archive "$rev" GRIM_Backend/po/calculation GRIM_Backend/po/example/dielectric_100mil.csv tools/GHOST/ghost_backend | tar -x -C "$FW_TREE"
fi
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
case "${1:-}" in
    B2check)
        shift
        OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python full_wave_regression.py "$@"
        exit ;;
    B2window)
        if [ "${2:-}" = "--fresh" ]; then python disk_band_ref.py; fi
        python disk_runs.py
        OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python -c 'from disk_runs import controls, refine_minimum; controls(); refine_minimum()'
        python disk_window_report.py
        exit ;;
esac
python dielectric_ref.py
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python dielectric_build.py
python dielectric_trial.py
python dielectric_focus.py
python dielectric_control.py
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python -c 'from dielectric_control import further; further()'
python dielectric_report.py
