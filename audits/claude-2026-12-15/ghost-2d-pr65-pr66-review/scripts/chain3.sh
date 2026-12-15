#!/bin/bash
bash SCRATCH/s/trun.sh SCRATCH/s/laud_comb.txt 2 SCRATCH/out/aud aud63.py &
bash SCRATCH/s/trun.sh SCRATCH/s/lram.txt 1 SCRATCH/out/ram &
wait; touch SCRATCH/out/chain3done
