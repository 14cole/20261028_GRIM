#!/bin/bash
cd "$(dirname "$0")"; R=$(cd .. && pwd)
while [ ! -f $R/out/chainQdone ]; do sleep 30; done
bash trun.sh l74x.txt 2 $R/out/x c74.py
echo done > $R/out/chainXdone
