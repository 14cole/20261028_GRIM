#!/bin/bash
set -eu
cd "$(dirname "$0")"
for f in 3 5 10; do
    for method in 48 30 48+35 PO; do
        python -B check.py "$1" "$method" "$f"
    done
done
python -B analyze.py
