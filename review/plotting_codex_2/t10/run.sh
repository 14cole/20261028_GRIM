#!/bin/bash
set -eu
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD:$PWD/tools/GHOST"
unset GRIM_ISAR_WORKING_SET_MB
# Fresh sessions write logs next to this script.
D=review/plotting_codex_2/t10
.venv/bin/python "$D/capacity.py" >"$D/capacity.txt"
bench() {
    name="$1"
    shift
    .venv/bin/python "$D/bench.py" "$@" >"$D/$name.csv" 2>"$D/$name.txt"
}
bench small 721 401
bench small_scope 721 401 --scope
bench whole 721 401 --natural
bench preflight 7200 2000 --natural
bench cropped_check 7200 2000 --composite-only
bench large 7200 2000 --scope
GRIM_ISAR_WORKING_SET_MB=6144 bench legacy 7200 2000 --composite-only
.venv/bin/python "$D/verify.py"
