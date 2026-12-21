set -eu
work=$(mktemp -d)
source src/env.sh "$Q"
"$P" -B src/version.py vref "$work" 4 128 lu
"$P" -B src/version.py voff "$work" 1 27 off
seed=$("$P" -B -c 'import json;print(json.load(open("raw/voff.json"))["target"]["seed"])')
echo "guided $seed"
"$P" -B src/version.py vguidedbase "$work" 1 27 auto 0 1 "$seed"
source src/env.sh "$X"
"$P" -B src/version.py vguidedfix "$work" 1 27 auto 0 1 "$seed"
