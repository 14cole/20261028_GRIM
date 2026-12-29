#!/bin/bash
# run.sh CHECKOUT SCRIPT [ARGS]: one of these scripts against a checkout. PYTHON names the Python with NumPy and SciPy.
here=$(cd "$(dirname "$0")" && pwd); tree=$(cd "$1" && pwd); script=$2; shift 2; cd "$here" || exit 1
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$tree:$tree/tools/GHOST "${PYTHON:-python3}" -W ignore "$script" "$tree" "$@"
