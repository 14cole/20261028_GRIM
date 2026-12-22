set -eu
pids=""
for pair in "0 2 base radial weighted" "1 2 joint stream weightedJoint" "2 4 weighted stream joint" "3 4 weightedJoint radial base";do
    set -- $pair
    cpu=$1;seed=$2;shift 2
    (for tag in "$@";do taskset -c "$cpu" "$P" -B vary.py "$seed" "$tag";done) >"logs/vary$cpu" 2>&1 &
    pids="$pids $!"
done
fail=0
for i in $pids;do wait "$i" || fail=1;done
test "$fail" = 0
for seed in 2 4;do "$P" -B vary.py "$seed" ref;done
"$P" -B vary.py report
