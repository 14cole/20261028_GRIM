set -eu
source src/env.sh "$BASE"
export TMPDIR=$(mktemp -d)
for f in nested foil;do
for arm in mem disk watch;do
 "$P" -B "$V/smoke.py" "$f" "$arm" 1
 test -z "$(ls -A "$TMPDIR")"
done;done
for f in nested foil;do
 "$P" -B "$V/smoke.py" "$f" watch 2
 test -z "$(ls -A "$TMPDIR")"
done
