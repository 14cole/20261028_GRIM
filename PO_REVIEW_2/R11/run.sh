#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python -B shapes.py
python -B dispatch.py
python -B controls.py
python -B laws.py
python -B report.py
