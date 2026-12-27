#!/bin/bash
# run.sh CHECKOUT SCRIPT: run one of these scripts against a checkout, in an empty work folder.
here=$(cd "$(dirname "$0")" && pwd); tree=$(cd "$1" && pwd); script=$2; shift 2
work=$(mktemp -d); mkdir -m 700 "$work/run"; cd "$work" || exit 1
HOME=$work XDG_CONFIG_HOME=$work/.config XDG_RUNTIME_DIR=$work/run QT_QPA_PLATFORM=offscreen MPLBACKEND=Agg \
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 TREE=$tree WORK=$work \
  PYTHONPATH="$tree:$tree/tools/GHOST:$here:$here/../UPD-013_014:$here/../../checks:$here/../../checks/moved" "${PYTHON:-python3}" -W ignore "$here/$script" "$@" 2>&1 | grep --line-buffered -v 'findfont\|propagateSizeHints'
