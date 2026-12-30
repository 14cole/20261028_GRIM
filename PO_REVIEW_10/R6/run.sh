#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python -B check.py generate
python -B check.py
