#!/bin/bash
until [ -f SCRATCH/s/lram.txt.done ]; do sleep 5; done
bash SCRATCH/s/trun.sh SCRATCH/s/lram2.txt 1 SCRATCH/out/ram; touch SCRATCH/out/chain4done
