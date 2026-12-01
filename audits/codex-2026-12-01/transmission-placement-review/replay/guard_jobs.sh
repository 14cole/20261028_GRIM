#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p guard_fields
for off in 0 0.001; do
    for vals in 'multi 6 6' 'native 6 8' 'multi 8 10' 'native 8 12' 'multi 10 14'; do
        set -- $vals
        out="guard_fields/${off}_${1}_${2}_${3}"
        [ -f "$out.json" ] || "$PYTHON" guard_probe.py "$SURVEY" "$off" "$1" "$2" "$3" "$out"
    done
done
