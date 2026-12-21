set -euo pipefail
H="$D"
scratch=$(mktemp -d)
cp -r "$X" "$scratch/g"
cp -r src fixtures "$scratch"
cd "$scratch"; source src/env.sh "$scratch/g"
"$P" -B "$H/harden.py" "$scratch/g" 830446b58bb5d629cc7f8893da814382fc17688cb088015b21e059a8bd6347d0
cmp -s guard.patch "$H/guard.patch" || cp -n guard.patch "$H/guard.patch"
export D="$H/bounded"
mkdir -p "$D"
"$P" -B -m unittest discover -s src -p test_trial.py > "$D/target.log" 2>&1 || { tail -20 "$D/target.log"; exit 1; }
tail -4 "$D/target.log"
"$P" -B "$H/campaign.py" firstthen:guard:1 biok:none:2 bifirst:rebuild:1 bilast:rebuild:4 > "$D/live1.log" 2>&1 & a=$!
"$P" -B "$H/campaign.py" biskip:skip:2 bitwice:twice:2 guarded:guard:2 jump:skip:2 twice:twice:2 guardlast:guard:4 > "$D/live2.log" 2>&1 & b=$!
"$P" -B "$H/campaign.py" mnone:none:0 mfirst:rebuild:1 mlast:rebuild:4 mlate:rebuild:2 > "$D/live3.log" 2>&1 & c=$!
"$P" -B "$H/campaign.py" seq > "$D/seq.log" 2>&1 & e=$!
err=0
for pid in "$a" "$b" "$c" "$e"; do wait "$pid" || err=1;done
tail -n 2 "$D"/{live1,live2,live3,seq}.log
"$P" -B "$H/campaign.py" desk > "$D/desk.log" 2>&1 & a=$!
cd "$scratch/g"
"$P" -B -m unittest discover -s tests > "$D/suite.log" 2>&1 || err=1
tail -n 12 "$D/suite.log"
wait "$a" || err=1
tail -n 2 "$D/desk.log";exit "$err"
