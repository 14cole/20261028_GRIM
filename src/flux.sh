#!/usr/bin/env bash
set -eu
export PYTHONPATH="$G:$PWD/src:$A/src"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/study.XXXXXXXX")
"$P" src/flux_ref.py "$1" "$tmp"
"$P" src/flux.py "$1" "$tmp"
