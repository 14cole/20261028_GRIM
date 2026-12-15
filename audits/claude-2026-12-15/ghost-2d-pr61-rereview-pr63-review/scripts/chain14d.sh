#!/bin/bash
until [ -e SCRATCH/out/chain14b.done ]; do sleep 20; done
cd SCRATCH/s; bash trun.sh lfi0.txt 2 SCRATCH/out/fi; bash trun.sh lfi.txt 4 SCRATCH/out/fi; touch SCRATCH/out/chain14d.done
