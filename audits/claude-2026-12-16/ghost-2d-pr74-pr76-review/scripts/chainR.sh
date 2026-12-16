#!/bin/bash
# restart after the machine reboot: everything resumes where its list left off (trun.sh skips finished tags)
cd "$(dirname "$0")"; R=$(cd .. && pwd)
( bash trun.sh l74r.txt 1 $R/out/r c74.py; bash trun.sh laud74.txt 1 $R/out/aud aud74.py ) &
bash trun.sh lcov18.txt 2 $R/out/cov
wait
bash trun.sh l74q.txt 1 $R/out/q c74.py; echo done > $R/out/chainQdone
bash trun.sh l74x.txt 2 $R/out/x c74.py; echo done > $R/out/chainXdone
