set -eu
pids=""
for i in 0 1 2 3;do
    "$P" -B panel.py "$i" "$@" >"logs/$1-$i" 2>&1 &
    pids="$pids $!"
done
fail=0
for i in $pids; do wait "$i" || fail=1;done
exit "$fail"
