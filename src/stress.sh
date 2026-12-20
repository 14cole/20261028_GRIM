#!/usr/bin/env bash
set -eu
export PYTHONPATH="$G:$PWD/src:$A/src"
here=$PWD
tmp=$(mktemp -d)
mkdir -p "$tmp/native"
(cd "$tmp"; "$P" "$here/src/native_ref.py" ellipse "$tmp")
printf '%s\n' 32 34 36 | xargs -P"${JOBS:-1}" -n1 sh -ec '
    for k in 12 0;do
        "$P" src/paired.py ellipse "$0" "$1" "$k"
    done
' "$tmp"
