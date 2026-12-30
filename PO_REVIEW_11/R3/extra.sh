#!/usr/bin/env bash
set -euo pipefail
for f in 9.999 10.001; do
    python -B shell.py "$1" 20 "$f"
    python -B shell.py "$1" 20 "$f" high
done
for n in 20 32;do
    python -B shell.py "$1" "$n" 10 sweep
done
