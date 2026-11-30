#!/bin/sh
set -eu
cd "$(dirname "$0")"
STOCK=${MAIN:?Set MAIN to merged shipping tree}
RESEARCH=${CAND:?Set CAND to archived controller tree at 22f04f5}
python generate.py
python run.py "$STOCK" "$RESEARCH" frozen --cpu "${CPU:-1}"
python run.py "$STOCK" "$RESEARCH" detector --cpu "${CPU:-1}"
python run.py "$STOCK" "$RESEARCH" fixedmesh --cpu "${CPU:-1}"
python run.py "$STOCK" "$RESEARCH" endtoend --cpu "${CPU:-1}"
OPENBLAS_NUM_THREADS=1 python match.py "$RESEARCH"
python run.py "$STOCK" "$RESEARCH" matched --cpu "${CPU:-1}"
python score.py > summary.json
