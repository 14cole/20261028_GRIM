set -eu
source src/env.sh "$B"
export TMPDIR=$(mktemp -d)
for case in nested foil;do
  i=0
  for arm in memory disk trace trace disk;do
    i=$((i+1))
    "$P" -B "$D/scripts/native_probe.py" "$case" "$arm" "$D/raw/spool-$case-$i.json"
    test -z "$(ls -A "$TMPDIR")"
    echo "$case $arm $i"
  done
done
