#!/bin/bash
# Start from the bench directory with the README environment.
set -eu
for name in small large
do
    for kind in full trial
    do
        date -u
        timeout 360 python -u sweep/run.py "$name" "$kind"
    done
done
