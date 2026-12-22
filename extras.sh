set -eu
for run in "$@";do
    pids=""
    for i in 0 1 2 3;do
        "$P" -B extras.py "$run" "$i" >"logs/$run-$i" 2>&1 &
        pids="$pids $!"
    done
    fail=0
    for i in $pids; do wait "$i" || fail=1;done
    test "$fail" = 0 || exit 1
done
