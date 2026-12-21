set -eu
source src/env.sh "$BASE"
for rule in "$@"; do
 "$P" -B "$V/foil_probe.py" "$rule" >"$V/foil-$rule.log" 2>&1 || { tail -14 "$V/foil-$rule.log";exit 1; }
done
