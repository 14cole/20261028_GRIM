#!/bin/bash
set -eu
cd "$(dirname "$0")"
for variant in project bisect;do
 for case in step slot;do
     dest="results/$case-1-$variant-5-8-r0"
     python timed.py "$dest" job.py "$case" 1 "$variant" 5 8 "$dest" > "$dest.log" 2>&1
 done
done
