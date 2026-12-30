#!/bin/bash
set -eu
cd "$(dirname "$0")"
for which in EFIE Hybrid PO; do
    for model in four wing plain; do
        python -B fields.py "$1" "$which" "$model"
    done
done
python -B analyze.py
