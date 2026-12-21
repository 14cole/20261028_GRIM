set -eu
for mode in auto compressed;do
    pids=()
    for lane in 0 1 2 3; do
        "$P" -B bench.py "$lane" "$mode" 3 >"$mode$lane.log" 2>&1 &
        pids+=("$!")
    done
    for pid in "${pids[@]}";do wait "$pid";done
done
