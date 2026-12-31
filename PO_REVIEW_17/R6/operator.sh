#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(cd "$1" && pwd)
tag=$2
python -B "$here/band.py" "$work" "$tag"
python -B "$here/shell.py" "$work" "$tag"
