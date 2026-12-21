set -eu
source src/env.sh "$Q"
"$P" -B src/cases.py timed 'grainlow' 'L F' 2
