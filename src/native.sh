#!/usr/bin/env bash
set -eu
export PYTHONPATH="$G:$PWD/src:$A/src"
tmp=$(mktemp -d)
tag=$1
"$P" src/native_ref.py "$tag" "$tmp"
printf '%s\n' 33 34 36 41 61 32 35 37 38 39 40 42 43 44 45 46 47 48 49 50 | xargs -P"${JOBS:-2}" -n1 "$P" src/live_trial.py "$tag" "$tmp"
