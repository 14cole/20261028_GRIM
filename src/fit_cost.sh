set -eu
source src/env.sh "$Q"
cd side
"$P" -B src/grid.py z900 260,900,grain,1.13,0,1,1,auto 'I Z' timed 1
"$P" -B src/grid.py z900 260,900,grain,1.13,0,1,1,auto 'Z I' timed 2
