set -eu
pids=""
for lane in 0 1 2;do
 taskset -c "$lane" "$P" q/paired.py "$lane" >logs/timing"$lane" 2>&1 &
 pids="$pids $!"
done
for p in $pids;do wait "$p";done
