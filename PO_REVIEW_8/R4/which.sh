#!/usr/bin/env bash
set -euo pipefail
for setting in '3 8 24 5' '4 8 16 5' '3 10 16 5' '4 10 16 5' '4 10 16 3'; do
    python -B which.py "$1" $setting
done
