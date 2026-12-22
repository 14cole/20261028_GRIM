set -eu
pids=""
for i in 0 1 2 3;do
    taskset -c "$i" "$P" -B guarded.py "$i" >"logs/guard$i" 2>&1 &
    pids="$pids $!"
done
fail=0
for i in $pids;do wait "$i" || fail=1;done
test "$fail" = 0
"$P" -B guarded.py report
