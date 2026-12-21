set -eu
r=$(mktemp -d)
cp -r "$X" "$r/g"
cp -r "$X" "$r/prev"
cp -r src fixtures "$r"
cd "$r"
source src/env.sh "$r/g"
"$P" -B "$D/scripts/build_stream.py" "$r/g"
cmp stream.patch "$D/stream.patch"
(cd "$r/prev"; git -c core.autocrlf=false apply --whitespace=nowarn -p3 "$T/guard.patch")
if [ "${1:-all}" = all ]; then
 "$P" -B -m unittest discover -s src -p test_trial.py
 (cd g; "$P" -B -m unittest discover -s tests)
 for label in prev g;do
   source src/env.sh "$r/$label"
   "$P" -B "$D/scripts/stream_cases.py" "$T" "$D/raw/$label.json"
 done
fi
source src/env.sh "$r/g"
"$P" -B "$D/scripts/restart.py" "$T" "$D/raw/resume.json"
i=0
for label in prev g g prev prev g;do
 i=$((i+1))
 source src/env.sh "$r/$label"
 "$P" -B "$D/scripts/clean.py" "$T" "$D/raw/clean-$i-$label.json"
done
