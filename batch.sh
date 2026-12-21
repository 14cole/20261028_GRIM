set -eu
names=(shield15 magnetic skew3750 cards)
pids=()
for cpu in 0 1 2 3;do
    "$P" -B pairs.py "${names[cpu]}" "$cpu" "$1" "$2" >"lane$cpu-$1.log" 2>&1 &
    pids+=("$!")
done
for pid in "${pids[@]}";do wait "$pid";done
