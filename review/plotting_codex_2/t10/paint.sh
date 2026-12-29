#!/bin/bash
set -eu
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD:$PWD/tools/GHOST"
unset GRIM_ISAR_WORKING_SET_MB
D=review/plotting_codex_2/t10
paint() {
    local name="$1"
    shift
    .venv/bin/python "$D/bench.py" "$@" --auto >"$D/paint_$name.csv" 2>"$D/paint_$name.txt"
}
paint whole 721 401 --natural
paint small 721 401
paint preflight 7200 2000 --natural
paint large 7200 2000 --scope
.venv/bin/python "$D/verify.py"
