set -eu
pids=()
for lane in 0 1 2 3; do
    "$P" -B repeat.py "$lane" >"repeat$lane.log" 2>&1 &
    pids+=("$!")
done
for pid in "${pids[@]}";do wait "$pid";done
"$P" -B repeat.py
