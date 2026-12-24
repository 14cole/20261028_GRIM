#!/bin/bash
# run.sh CHECKOUT SCRIPT: run one of these scripts against a checkout, in an empty work folder.
here=$(cd "$(dirname "$0")" && pwd); tree=$(cd "$1" && pwd); script=$2; shift 2
work=$(mktemp -d); mkdir -m 700 "$work/run"
HOME=$work XDG_CONFIG_HOME=$work/.config XDG_RUNTIME_DIR=$work/run QT_QPA_PLATFORM=offscreen MPLBACKEND=Agg \
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 TREE=$tree WORK=$work \
  PYTHONPATH="$tree:$tree/tools/GHOST:$here:$here/../../checks" "${PYTHON:-python3}" "$here/$script" "$@" 2>&1 | grep -v 'findfont\|propagateSizeHints'
