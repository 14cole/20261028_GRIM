set -eu
source src/env.sh "$Q"
cd side
"$P" -B src/grid.py zdirect 260,900,grain,1.13,0,1,1,off 'dense I A Z'
"$P" -B src/grid.py z900 260,900,grain,1.13,0,1,1,auto 'dense Z'
