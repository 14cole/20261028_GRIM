set -eu
for i in 0 1 2 3;do
 taskset -c "$i" "$P" q/controlled.py "$i" > logs/controlled$i 2>&1 &
done
wait
