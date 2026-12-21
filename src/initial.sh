set -eu
source src/env.sh "$Q"
work=$(mktemp -d)
"$P" -B src/version.py vlu "$work" 4 128 lu
"$P" -B src/version.py vbase "$work" 4 27 auto
"$P" -B src/version.py vfirst "$work" 1 27 auto
"$P" -B src/version.py vwide "$work" 4 256 auto
