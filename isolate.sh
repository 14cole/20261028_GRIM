set -eu
pids=""
for pair in "0 radial stream" "1 baseRhs jointRhs" "2 weighted weightedJoint" "3 denseJoint";do
    set -- $pair
    cpu=$1;shift
    (for tag in "$@";do taskset -c "$cpu" "$P" -B isolate.py "$tag";done) >"logs/isolate$cpu" 2>&1 &
    pids="$pids $!"
done
fail=0
for i in $pids;do wait "$i" || fail=1;done
test "$fail" = 0
"$P" -B isolate.py ref
"$P" -B isolate.py report
