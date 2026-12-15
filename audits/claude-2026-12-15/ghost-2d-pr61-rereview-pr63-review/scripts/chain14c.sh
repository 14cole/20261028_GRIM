#!/bin/bash
# Remaining audits two at a time (the largest needs 5.5 GiB), then the timed PR #61 runs alone.
cd SCRATCH/s; bash trun.sh laud2.txt 2 SCRATCH/out/aud aud63.py
sleep 5; ./chain14b.sh
