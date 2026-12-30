#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
git diff --exit-code c7edff98ee165cc1e925faa015015b7656e497e1 -- ../../GRIM_Backend ../../tools/GHOST
export PYTHONDONTWRITEBYTECODE=1
python reference.py
python rays.py
python identification.py
python check_path.py
python analyze.py
