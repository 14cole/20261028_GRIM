#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for setting in 'std 6' 'std 5' 'flip 5' trial po option; do
    python -B run.py "$1" $setting
done
python -B score.py
