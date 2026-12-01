#!/bin/sh
set -eu
: "${CLAUDE_SURVEY:?}" "${GRIM_ROOT:?}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
py=${PYTHON:-python}
mkdir -p results
for ghz in 1 5 15; do
    for spec in '5 8' '8 12'; do
        set -- $spec
        "$py" preflight.py "$CLAUDE_SURVEY" "$GRIM_ROOT" --freq "$ghz" --ppw "$1" --depth "$2" --out "results/${ghz}GHz-${1}ppw.json"
    done
done
"$py" preflight.py "$CLAUDE_SURVEY" "$GRIM_ROOT" --validate --out results/checks.json
"$py" tag_graph.py
