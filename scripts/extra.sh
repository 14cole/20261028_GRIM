set -eu
for n in 272 544;do
 ref=$(mktemp -d)
 desc=$n,100,circle,1,270,1,1,auto
 source src/env.sh "$B"
 "$P" -B "$D/scripts/multilist.py" "$desc" dense dense audit "$ref" > "$D/raw/mesh-$n-dense.json"
 source src/env.sh "$X"
 "$P" -B "$D/scripts/multilist.py" "$desc" W two audit "$ref" > "$D/raw/mesh-$n-two.json"
done
ref=$(mktemp -d)
source src/env.sh "$B"
"$P" -B "$D/scripts/multilist.py" 300,12,grain,1,777,1,1,auto dense dense audit "$ref" > "$D/raw/trim-dense.json"
source src/env.sh "$X"
"$P" -B "$D/scripts/trim.py" 300,12,grain,1,777,1,1,auto W trim audit "$ref" > "$D/raw/trim-test.json"
