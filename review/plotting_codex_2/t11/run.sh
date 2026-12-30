#!/bin/bash
set -eu
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD:$PWD/tools/GHOST"
D=review/plotting_codex_2/t11
one() {
    local name="$1" scale="$2"
    shift 2
    QT_SCALE_FACTOR="$scale" .venv/bin/python "$D/$name.py" "$@" >"$D/$name-$scale.log"
    tail -n +2 "$D/$name-$scale.log" >"$D/$name-$scale.csv"
}
if [[ "${1:-}" != short ]]; then
    one soak 1.5 7200 2 &
    first=$!
    one soak 2 7200 2 &
    second=$!
    wait "$first"
    wait "$second"
fi
for scale in 1.5 2; do
    one busy "$scale" 300
    one pixels "$scale" 60
done
.venv/bin/python "$D/summary.py"
