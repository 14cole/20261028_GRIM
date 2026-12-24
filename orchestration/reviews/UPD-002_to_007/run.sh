#!/bin/bash
# run.sh CHECKOUT SCRIPT [args]: run one of these scripts against a checkout, with an empty home folder.
here=$(cd "$(dirname "$0")" && pwd); tree=$(cd "$1" && pwd); script=$2; shift 2
home=$(mktemp -d); mkdir -m 700 "$home/run"
HOME=$home XDG_CONFIG_HOME=$home/.config XDG_RUNTIME_DIR=$home/run QT_QPA_PLATFORM=offscreen MPLBACKEND=Agg \
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$tree/tools/FREDDY:$here" "${PYTHON:-python3}" "$here/$script" "$@" 2>&1 | grep -v 'findfont\|propagateSizeHints'
