#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$1
for draw in A C;do
    date -u
    python -Bu project19.py "$work" "$draw"
    python -Bu solve19.py "$work" "$draw"
done
