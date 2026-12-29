#!/bin/bash
# run.sh CHECKOUT SCRIPT [ARGS]: one of the scripts in this folder. With TRIAL=choice the trial change of find_round_body (fixed.py) is made in memory first.
# PYTHON is a Python with GRIM's packages. What a script saves goes to ./out. t13.py also needs ../po/rwg.so, see ../po/run.sh.
T=$(cd "$1" && pwd); script=$2; shift 2; cd "$(dirname "$0")"; here=$PWD; mkdir -p out; cd out
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$T:$T/tools/GHOST:$here/../po"
if [ -n "$TRIAL" ]; then exec "${PYTHON:-python}" -W ignore "$here/mine.py" "$T" "$TRIAL" "$script" "$@"; fi
exec "${PYTHON:-python}" -W ignore "$here/$script" "$T" "$@"
