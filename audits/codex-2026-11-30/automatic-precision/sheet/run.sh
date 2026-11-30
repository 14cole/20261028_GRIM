#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
python run.py "$1"
