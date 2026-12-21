set -eu
source src/env.sh "$Q"
"$P" -B src/cases.py audit 'q100 petal tilt warm degree2 offset lossy2 petal2' 'dense E F' 3
"$P" -B src/cases.py audit 'q400 s1 s3 s7 s33 dual grainlow c768 fine' 'dense F' 3
