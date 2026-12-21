set -eu
source src/env.sh "$Q"
"$P" -B src/cases.py audit 'grainlow offset lossy2 petal2' 'dense W R I' 2
"$P" -B src/cases.py audit 'q100 s1 s3 s7 petal tilt warm degree2' 'dense R' 2
"$P" -B src/cases.py audit 'q400 c768' 'dense W I' 2
