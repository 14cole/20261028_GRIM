set -eu
for i in 0 1 2 3;do
 taskset -c "$i" "$P" q/time74.py "$i" 4 > logs/time$i 2>&1 &
done
wait
