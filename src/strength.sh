set -eu
source src/env.sh "$Q"
"$P" -B src/cases.py audit 's1 s3 s7 grainlow' 'dense E L' 2
