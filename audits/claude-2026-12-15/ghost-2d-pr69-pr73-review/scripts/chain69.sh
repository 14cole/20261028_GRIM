#!/bin/bash
cd SCRATCH/s
while pgrep -f "trun.sh l69c.txt" > /dev/null; do sleep 20; done
bash trun.sh l69e1.txt 2 SCRATCH/out/e c67.py
bash trun.sh laud69.txt 1 SCRATCH/out/aud aud63.py
bash trun.sh l69e2.txt 1 SCRATCH/out/e c67.py
echo done > SCRATCH/out/chain69done
