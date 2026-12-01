#!/bin/bash
set -eu
cd "$(dirname "$0")"
for case in step slot;do
 for split in 1 4;do
   dest=results/$case-$split-strict-20-0-r0
   python timed.py "$dest" job.py "$case" "$split" strict 20 0 "$dest" > "$dest.log" 2>&1
 done
done
