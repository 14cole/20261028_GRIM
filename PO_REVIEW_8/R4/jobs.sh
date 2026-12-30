#!/usr/bin/env bash
set -euo pipefail
for key in full quad offset; do
    for n in 2 3; do
        for f in 3 5; do python -B fast.py "$1" "$key" "$n" "$f"; done
    done
    if [[ $key != full ]]; then
        for m in po option; do python -B held.py "$key" "$m"; done
    fi
done
