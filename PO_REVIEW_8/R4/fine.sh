#!/usr/bin/env bash
set -euo pipefail
for shape in full quad offset; do
    for f in 3 5; do python -B fast.py "$1" "$shape" 3 "$f" high; done
done
