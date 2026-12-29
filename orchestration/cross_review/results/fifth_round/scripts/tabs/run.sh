#!/bin/bash
# run.sh CHECKOUT SCRIPT [ARGS]: one of these scripts against a checkout, without GRIM's window. PYTHON names the Python with PySide6.
here=$(cd "$(dirname "$0")" && pwd); tree=$(cd "$1" && pwd); shift; cd "$here" || exit 1
QT_QPA_PLATFORM=offscreen MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$tree:$tree/tools/GHOST:$tree/tools/FREDDY "${PYTHON:-python3}" -W ignore "$@"
