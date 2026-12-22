set -eu
pids=""
for i in 0 1 2 3
do
 taskset -c "$i" "$P" q/clock.py "$i" >logs/timing"$i" 2>&1 &
 pids="$pids $!"
done
for p in $pids;do wait "$p";done
