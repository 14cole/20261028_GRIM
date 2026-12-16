#!/bin/bash
cd "$(dirname "$0")"; R=$(cd .. && pwd)
bash trun.sh l74t.txt 3 $R/out/t c74.py
bash trun.sh l74s.txt 3 $R/out/s c74.py
echo done > $R/out/chain74done
