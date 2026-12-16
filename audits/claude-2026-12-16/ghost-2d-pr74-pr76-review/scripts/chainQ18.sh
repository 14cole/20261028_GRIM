#!/bin/bash
cd "$(dirname "$0")"; R=$(cd .. && pwd)
while pgrep -f "aud74.py|lcov18.txt|theory74.py|l74c.txt" > /dev/null; do sleep 20; done
bash trun.sh l74q.txt 1 $R/out/q c74.py
echo done > $R/out/chainQdone
