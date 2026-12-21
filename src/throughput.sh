set -eu
source src/env.sh "$Q"
"$P" -B src/cases.py timed 'big' 'R E' 2
"$P" -B src/cases.py timed 'q400' 'W R I E' 2
"$P" -B src/cases.py timed 'grainlow' 'W R E' 2
